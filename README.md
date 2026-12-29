# wechat-article-lint

**状态 / Status:** New project / 新项目，版本 0.1.0。尚无用户量与星标数据。  
**Status:** New project, version 0.1.0. No user or star counts are available yet.

## 用途 / Purpose

检查 Markdown 格式的微信公众号文章草稿，包括标题、字符数、空行、图片数量和常见 AI 套话词。工具只使用 Python 标准库，不会修改输入文件。

Lint Markdown drafts for WeChat public-account articles: title, character count, blank lines, image count, and common AI-style clichés. It uses only the Python standard library and never modifies input files.

## 安装 / Installation

需要 Python 3.9 或更高版本。可在项目目录安装：

```sh
python -m pip install .
```

也可以直接运行单文件：

```sh
python wechat_article_lint.py examples/article.md
```

Requires Python 3.9+. Install from the project directory with `python -m pip install .`, or run the module directly as shown above.

## 运行 / Usage

```sh
wechat-article-lint examples/article.md
wechat-article-lint draft.md --min-chars 500 --max-chars 2000 --min-images 2
wechat-article-lint draft.md --allow-blank-lines --json
cat draft.md | wechat-article-lint - --json
```

默认要求去除空白后 3000–4000 字、至少 6 张图片，标题不超过 64 字，且正文段间不留空行。参数可调整。

Defaults: 3000–4000 non-whitespace characters, at least 6 images, a title no longer than 64 characters, and no blank lines between body lines. These thresholds can be adjusted.

## 输出 / Output

人类可读模式先给出统计行，再列出问题和最终结果。`--json` 输出包含 `ok`、统计字段、`cliche_hits`、`issues` 和 `summary` 的 JSON 对象，适合脚本读取。退出码：`0` 无问题，`1` 发现规范问题，`2` 用法或输入读取错误。

Human-readable output starts with a statistics line, followed by findings and a final status. `--json` emits a JSON object with stable report fields. Exit codes: `0` clean, `1` lint findings, `2` usage or input-read error.

## 路线图 / Roadmap

- 增加可选配置文件支持。
- 补充更多 Markdown 图片写法与规则测试。
- 根据实际使用反馈完善规范选项。

## 贡献 / Contributing

欢迎提交问题报告和改进建议。贡献代码时请附上可复现的测试，并运行：

```sh
python -m unittest discover -s tests -v
```

Issues, suggestions, and tested contributions are welcome. Please include reproducible tests and run the command above before submitting changes.
