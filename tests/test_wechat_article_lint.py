"""Unit tests for the wechat_article_lint module."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import wechat_article_lint  # noqa: E402


class LintMarkdownTests(unittest.TestCase):
    """Exercise lint rules and CLI behavior."""

    def test_compliant_article_with_small_thresholds(self) -> None:
        """A short, clean draft can pass when thresholds are lowered."""
        text = "# 清晰标题\n正文内容足够。![图](one.jpg)<img src='two.jpg'>"
        report = wechat_article_lint.lint_markdown(
            text, min_chars=1, max_chars=100, min_images=2
        )
        self.assertTrue(report["ok"])
        self.assertEqual(report["image_count"], 2)
        self.assertEqual(report["title"], "清晰标题")

    def test_missing_title(self) -> None:
        """A missing Markdown title is reported."""
        report = wechat_article_lint.lint_markdown(
            "正文", min_chars=0, max_chars=20, min_images=0
        )
        self.assertIn("missing_title", [item["code"] for item in report["issues"]])

    def test_article_too_short(self) -> None:
        """Text below the configured minimum is reported."""
        report = wechat_article_lint.lint_markdown(
            "# 标题\n短文", min_chars=20, max_chars=100, min_images=0
        )
        self.assertIn(
            "article_too_short", [item["code"] for item in report["issues"]]
        )

    def test_blank_lines(self) -> None:
        """Body blank lines are counted and rejected by default."""
        report = wechat_article_lint.lint_markdown(
            "# 标题\n正文\n\n下一段", min_chars=0, max_chars=100, min_images=0
        )
        self.assertEqual(report["blank_line_count"], 1)
        self.assertIn("blank_lines_found", [item["code"] for item in report["issues"]])

    def test_too_few_images(self) -> None:
        """Image count below the threshold is reported."""
        report = wechat_article_lint.lint_markdown(
            "# 标题\n正文", min_chars=0, max_chars=100, min_images=1
        )
        self.assertIn("too_few_images", [item["code"] for item in report["issues"]])

    def test_cliche_hit(self) -> None:
        """Cliché words appear in both hits and issue details."""
        report = wechat_article_lint.lint_markdown(
            "# 标题\n总而言之，做好准备。", min_chars=0, max_chars=100, min_images=0
        )
        self.assertEqual(report["cliche_hits"], [{"word": "总而言之", "count": 1}])
        self.assertIn("cliche_words_found", [item["code"] for item in report["issues"]])

    def test_json_structure(self) -> None:
        """JSON output is valid and contains stable report fields."""
        report = wechat_article_lint.lint_markdown(
            "# 标题\n内容", min_chars=0, max_chars=100, min_images=0
        )
        encoded = json.dumps(report, ensure_ascii=False, indent=2)
        decoded: dict[str, Any] = json.loads(encoded)
        self.assertEqual(
            set(decoded),
            {
                "ok",
                "title",
                "title_length",
                "char_count",
                "paragraph_count",
                "blank_line_count",
                "image_count",
                "cliche_hits",
                "issues",
                "summary",
            },
        )

    def test_main_exit_codes(self) -> None:
        """CLI returns zero for clean input, one for findings, and two for IO."""
        with tempfile.TemporaryDirectory() as directory:
            clean = Path(directory) / "clean.md"
            clean.write_text("# 标题\n正文", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = wechat_article_lint.main(
                    [str(clean), "--min-chars", "0", "--max-chars", "100", "--min-images", "0"]
                )
            self.assertEqual(code, 0)

            missing = Path(directory) / "missing.md"
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = wechat_article_lint.main([str(missing)])
            self.assertEqual(code, 2)

            with contextlib.redirect_stdout(io.StringIO()):
                code = wechat_article_lint.main([str(clean)])
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
