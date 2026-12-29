"""Lint Markdown drafts for WeChat public-account articles."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Sequence, TextIO

CLICHE_WORDS: tuple[str, ...] = (
    "值得注意的是",
    "总而言之",
    "综上所述",
    "不难发现",
    "在当今",
    "随着科技的发展",
    "赋能",
    "抓手",
    "闭环",
    "让我们一起",
    "不可或缺",
    "至关重要",
    "深入探讨",
    "全面解析",
    "本文将",
    "首先其次最后",
)

_MARKDOWN_IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_HTML_IMAGE_RE = re.compile(r"<img\b", re.IGNORECASE)


def lint_markdown(
    text: str,
    min_chars: int = 3000,
    max_chars: int = 4000,
    min_images: int = 6,
    max_title_chars: int = 64,
    allow_blank_lines: bool = False,
) -> dict[str, Any]:
    """Check a Markdown article and return a stable, JSON-serializable report."""
    lines = text.splitlines()
    title: str | None = None
    title_index: int | None = None
    for index, line in enumerate(lines):
        if line.startswith("# "):
            title = line[2:].strip()
            title_index = index
            break

    char_count = len("".join(text.split()))
    image_count = len(_MARKDOWN_IMAGE_RE.findall(text)) + len(
        _HTML_IMAGE_RE.findall(text)
    )

    # Ignore whitespace-only lines at the very beginning and end of the file.
    first_content = next(
        (index for index, line in enumerate(lines) if line.strip()), None
    )
    last_content = next(
        (index for index in range(len(lines) - 1, -1, -1) if lines[index].strip()),
        None,
    )
    if first_content is None or last_content is None:
        body_lines: list[str] = []
    else:
        body_lines = lines[first_content : last_content + 1]

    blank_line_count = sum(1 for line in body_lines if not line.strip())
    paragraph_count = sum(1 for line in body_lines if line.strip())

    cliche_hits = [
        {"word": word, "count": text.count(word)}
        for word in CLICHE_WORDS
        if text.count(word) > 0
    ]
    issues: list[dict[str, str]] = []

    def add_issue(code: str, message: str) -> None:
        """Append one issue while preserving the report's stable shape."""
        issues.append({"code": code, "message": message})

    if not text.strip():
        add_issue("empty_input", "输入内容为空。")
        return {
            "ok": False,
            "title": None,
            "title_length": 0,
            "char_count": 0,
            "paragraph_count": 0,
            "blank_line_count": 0,
            "image_count": 0,
            "cliche_hits": [],
            "issues": issues,
            "summary": {"issue_count": len(issues)},
        }

    title_length = len(title) if title is not None else 0
    if title is None:
        add_issue("missing_title", "未找到以「# 」开头的文章标题。")
    elif title_length > max_title_chars:
        add_issue(
            "title_too_long",
            f"标题长度为 {title_length} 字，超过上限 {max_title_chars} 字。",
        )

    if char_count < min_chars:
        add_issue(
            "article_too_short",
            f"正文去除空白后为 {char_count} 字，目标区间为 {min_chars}–{max_chars} 字。",
        )
    elif char_count > max_chars:
        add_issue(
            "article_too_long",
            f"正文去除空白后为 {char_count} 字，目标区间为 {min_chars}–{max_chars} 字。",
        )

    if blank_line_count > 0 and not allow_blank_lines:
        add_issue(
            "blank_lines_found",
            f"发现 {blank_line_count} 个正文空行；公众号排版规范要求段间不留空行。",
        )

    if image_count < min_images:
        add_issue(
            "too_few_images",
            f"图片数量为 {image_count}，少于要求的 {min_images} 张。",
        )

    if cliche_hits:
        details = "、".join(
            f"{hit['word']}（{hit['count']}次）" for hit in cliche_hits
        )
        add_issue("cliche_words_found", f"发现 AI 套话词：{details}。")

    return {
        "ok": not issues,
        "title": title,
        "title_length": title_length,
        "char_count": char_count,
        "paragraph_count": paragraph_count,
        "blank_line_count": blank_line_count,
        "image_count": image_count,
        "cliche_hits": cliche_hits,
        "issues": issues,
        "summary": {"issue_count": len(issues)},
    }


def format_human_report(report: dict[str, Any]) -> str:
    """Format a lint report for terminal readers."""
    title = report["title"] if report["title"] is not None else "（缺失）"
    hits = report["cliche_hits"]
    hit_text = (
        "、".join(f"{hit['word']}（{hit['count']}次）" for hit in hits)
        if hits
        else "无"
    )
    lines = [
        "统计："
        f"标题={title}；字数={report['char_count']}；"
        f"段落={report['paragraph_count']}；空行={report['blank_line_count']}；"
        f"图片={report['image_count']}；套话命中={hit_text}"
    ]
    lines.extend(
        f"- [{issue['code']}] {issue['message']}" for issue in report["issues"]
    )
    if report["ok"]:
        lines.append("OK：未发现问题。")
    else:
        lines.append(f"共发现 {report['summary']['issue_count']} 个问题。")
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description="检查 Markdown 格式的微信公众号文章草稿规范。"
    )
    parser.add_argument("path", help="Markdown 文件路径，或使用 - 从 stdin 读取")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出报告")
    parser.add_argument("--min-chars", type=int, default=3000, help="最少字符数")
    parser.add_argument("--max-chars", type=int, default=4000, help="最多字符数")
    parser.add_argument("--min-images", type=int, default=6, help="最少图片数")
    parser.add_argument(
        "--max-title-chars", type=int, default=64, help="标题最大字符数"
    )
    parser.add_argument(
        "--allow-blank-lines", action="store_true", help="允许正文中出现空行"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return 0 for clean, 1 for lint findings, or 2 for errors."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.min_chars < 0 or args.max_chars < 0:
        parser.error("--min-chars 和 --max-chars 必须大于或等于 0")
    if args.min_chars > args.max_chars:
        parser.error("--min-chars 不能大于 --max-chars")
    if args.min_images < 0 or args.max_title_chars < 0:
        parser.error("--min-images 和 --max-title-chars 必须大于或等于 0")

    try:
        if args.path == "-":
            text = sys.stdin.read()
        else:
            text = Path(args.path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"错误：无法读取输入：{exc}", file=sys.stderr)
        return 2

    report = lint_markdown(
        text,
        min_chars=args.min_chars,
        max_chars=args.max_chars,
        min_images=args.min_images,
        max_title_chars=args.max_title_chars,
        allow_blank_lines=args.allow_blank_lines,
    )
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_human_report(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
