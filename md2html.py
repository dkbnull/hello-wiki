#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
将项目中的 Markdown 文章批量导出为 HTML（README.md 除外）。

特点：
- 元素风格为 Typora GitHub 主题
- Mermaid UML 通过 mermaid.js 在浏览器端渲染
- 代码块通过 Pygments 高亮，配色基于 CodeMirror 的 cm-* 颜色
- 增量转换：同名 HTML 已存在则跳过

依赖：
- Markdown、Pygments（见 requirements.txt）
- Python 3.7+

用法：
    python md2html.py            # 增量转换（已有 HTML 则跳过）
    python md2html.py --force    # 强制重新转换所有 md（覆盖已有 HTML）
    python md2html.py --clean    # 删除脚本生成的所有 HTML
"""

import os
import re
import html
import sys

# --------------------------------------------------------------------------- #
# 项目根目录（用于遍历 Markdown 文件、计算相对路径）
# --------------------------------------------------------------------------- #
ROOT = os.path.dirname(os.path.abspath(__file__))

import markdown
from pygments.style import Style
from pygments.token import (
    Keyword, Name, Comment, String, Error, Number, Operator, Generic,
    Text, Whitespace, Punctuation, Literal,
)
from pygments.formatters import HtmlFormatter


# --------------------------------------------------------------------------- #
# 路径与过滤规则
# --------------------------------------------------------------------------- #
EXCLUDE_FILENAMES = {"README.md"}
# 默认增量转换：同名 HTML 已存在则跳过
SKIP_IF_HTML_EXISTS = True


# --------------------------------------------------------------------------- #
# 基础 CSS：Typora GitHub 主题风格
# --------------------------------------------------------------------------- #
BASE_CSS = r"""
:root {
    --bg-color: #ffffff;
    --text-color: #333333;
    --select-text-bg-color: #B5D6FC;
    --monospace: "Lucida Console", Consolas, "Courier", monospace;
}
html {
    font-size: 16px;
    background-color: var(--bg-color);
    color: var(--text-color);
    font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
    -webkit-font-smoothing: antialiased;
}
body {
    margin: 0px;
    padding: 0px;
    font-family: "Open Sans", "Clear Sans", "Helvetica Neue", Helvetica, Arial, sans-serif;
    color: rgb(51, 51, 51);
    line-height: 1.6;
    -webkit-font-smoothing: antialiased;
    tab-size: 4;
}
body.typora-export { padding-left: 30px; padding-right: 30px; }
#write {
    max-width: 860px;
    margin: 0px auto;
    padding: 30px 30px 100px;
    word-break: normal;
    word-wrap: break-word;
    position: relative;
    white-space: normal;
    overflow-x: visible;
}
img { max-width: 100%; vertical-align: middle; }
a { color: rgb(65, 131, 196); text-decoration: none; }
a:hover { text-decoration: underline; }
h1, h2, h3, h4, h5, h6 {
    position: relative;
    margin-top: 1rem;
    margin-bottom: 1rem;
    font-weight: bold;
    line-height: 1.4;
    cursor: text;
}
h1 { padding-bottom: 0.3em; font-size: 2.25em; line-height: 1.2; border-bottom: 1px solid rgb(238, 238, 238); }
h2 { padding-bottom: 0.3em; font-size: 1.75em; line-height: 1.225; border-bottom: 1px solid rgb(238, 238, 238); }
h3 { font-size: 1.5em; line-height: 1.43; }
h4 { font-size: 1.25em; }
h5 { font-size: 1em; }
h6 { font-size: 1em; color: rgb(119, 119, 119); }
h1 tt, h1 code, h2 tt, h2 code, h3 tt, h3 code,
h4 tt, h4 code, h5 tt, h5 code, h6 tt, h6 code { font-size: inherit; }
p, blockquote, ul, ol, dl, table { margin: 0.8em 0px; }
li > ol, li > ul { margin: 0px; }
hr {
    height: 2px;
    padding: 0px;
    margin: 16px 0px;
    background-color: rgb(231, 231, 231);
    border: 0px none;
    overflow: hidden;
}
ul, ol { padding-left: 30px; }
ul:first-child, ol:first-child { margin-top: 0px; }
ul:last-child, ol:last-child { margin-bottom: 0px; }
blockquote {
    border-left: 4px solid rgb(223, 226, 229);
    padding: 0px 15px;
    color: rgb(119, 119, 119);
    margin: 1rem 0px;
}
blockquote > :last-child { margin-bottom: 0px; }
blockquote > :first-child { margin-top: 0px; }
table {
    padding: 0px;
    word-break: initial;
    border-collapse: collapse;
    border-spacing: 0px;
    width: 100%;
    overflow: auto;
    text-align: left;
}
table tr { border-top: 1px solid rgb(223, 226, 229); margin: 0px; padding: 0px; }
table tr:nth-child(2n), thead { background-color: rgb(248, 248, 248); }
table tr th {
    font-weight: bold;
    border: 1px solid rgb(223, 226, 229);
    text-align: left;
    margin: 0px;
    padding: 6px 13px;
}
table tr td { border: 1px solid rgb(223, 226, 229); text-align: left; margin: 0px; padding: 6px 13px; }

/* 行内代码 */
code, tt {
    font-family: var(--monospace);
    border: 1px solid rgb(231, 234, 237);
    background-color: rgb(243, 244, 244);
    border-radius: 3px;
    padding: 0px 2px;
    font-size: 1.0em;
}

/* 代码块容器（Pygments codehilite 输出 <div class="codehilite"><pre>...</pre></div>） */
.codehilite {
    background-color: rgb(248, 248, 248);
    border: 1px solid rgb(231, 234, 237);
    border-radius: 3px;
    margin: 15px 0px;
    padding: 8px 12px 6px;
    font-size: 1.0em;
    overflow-x: auto;
}
.codehilite pre {
    margin: 0px;
    padding: 0px;
    background: transparent;
    border: 0px;
    overflow: visible;
    white-space: pre;
}
.codehilite pre code {
    font-family: var(--monospace);
    border: 0px;
    background: transparent;
    padding: 0px;
    font-size: inherit;
}

/* 无语言标记的代码块（fenced_code 未走 codehilite） */
pre {
    background-color: rgb(248, 248, 248);
    border: 1px solid rgb(231, 234, 237);
    border-radius: 3px;
    margin: 15px 0px;
    padding: 8px 12px;
    font-size: 1.0em;
    overflow-x: auto;
}
pre code {
    font-family: var(--monospace);
    border: 0px;
    background: transparent;
    padding: 0px;
    font-size: inherit;
}

/* Mermaid 容器 */
.mermaid { text-align: center; margin: 20px 0px; }

@media screen and (max-width: 500px) {
    body.typora-export { padding-left: 0px; padding-right: 0px; }
    #write { padding-left: 20px; padding-right: 20px; }
}
"""


# --------------------------------------------------------------------------- #
# Pygments 自定义配色：对齐参考 HTML 的 CodeMirror 颜色
# --------------------------------------------------------------------------- #
class CodemirrorStyle(Style):
    """配色基于 CodeMirror 的 cm-* 颜色。"""
    default_style = ""
    styles = {
        Text:                      "",
        Whitespace:                "",
        Comment:                   "italic #AA5500",      # cm-comment
        Comment.Preproc:           "#555555",             # cm-meta
        Comment.Special:           "italic #AA5500",
        Keyword:                   "bold #770088",        # cm-keyword
        Keyword.Type:              "#770088",
        Keyword.Constant:          "#770088",
        Operator:                  "#981A1A",             # cm-operator
        Operator.Word:             "bold #770088",
        Punctuation:               "#333333",
        Name:                      "",
        Name.Builtin:              "#3300AA",             # cm-builtin
        Name.Function:             "#0000FF",             # cm-def
        Name.Class:                "#0000FF",
        Name.Namespace:            "#0000FF",
        Name.Exception:            "bold #0000FF",
        Name.Variable:             "#000000",             # cm-variable
        Name.Variable.Instance:    "#0055AA",             # cm-variable-2
        Name.Variable.Class:       "#008855",             # cm-variable-3
        Name.Attribute:            "#0000CC",             # cm-attribute
        Name.Tag:                  "#117700",             # cm-tag
        Name.Decorator:            "#AA5500",
        Name.Label:                "#0000FF",
        Literal:                   "",
        Literal.Number:            "#116644",             # cm-number
        Literal.String:            "#AA1111",             # cm-string
        Literal.String.Double:     "#AA1111",
        Literal.String.Single:     "#AA1111",
        Literal.String.Backtick:   "#FF5500",             # cm-string-2
        Literal.String.Symbol:     "#AA1111",
        Literal.String.Interpol:   "#AA1111",
        Literal.String.Doc:        "italic #AA1111",
        Generic.Heading:           "bold #0000FF",
        Generic.Subheading:        "bold #800080",
        Generic.Deleted:           "#A61717",
        Generic.Inserted:          "#008844",
        Generic.Error:             "bold #FF0000",
        Generic.Emph:              "italic",
        Generic.Strong:            "bold",
        Error:                     "bold #FF0000",
    }


def build_pygments_css():
    formatter = HtmlFormatter(style=CodemirrorStyle, css_class="codehilite")
    return formatter.get_style_defs(".codehilite")


# --------------------------------------------------------------------------- #
# HTML 模板
# --------------------------------------------------------------------------- #
HTML_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link href="https://fonts.loli.net/css?family=Open+Sans:400italic,700italic,700,400&subset=latin,latin-ext" rel="stylesheet" type="text/css" />
<style type="text/css">
{base_css}
{pygments_css}
</style>
</head>
<body class="typora-export os-windows">
<div id="write">
{body}
</div>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
<script>
mermaid.initialize({{
    startOnLoad: true,
    flowchart: {{ useMaxWidth: true, htmlLabels: true, curve: 'basis' }},
    securityLevel: 'loose',
    theme: 'default'
}});
</script>
</body>
</html>
"""


# --------------------------------------------------------------------------- #
# 转换核心
# --------------------------------------------------------------------------- #
def convert_md_to_html(md_text):
    """将 Markdown 文本转换为 HTML body 片段（含 Mermaid 占位恢复）。"""
    mermaid_blocks = []

    def save_mermaid(match):
        idx = len(mermaid_blocks)
        mermaid_blocks.append(match.group(1))
        # 用占位 div，前后留空行确保 markdown 作为 HTML 块透传
        return '\n\n<div class="mermaid-placeholder" data-index="{0}"></div>\n\n'.format(idx)

    # 预处理 mermaid 代码块（兼容 ``` 和 ~~~ 围栏）
    md_text = re.sub(r'```mermaid\s*\n(.*?)\n```', save_mermaid, md_text, flags=re.DOTALL)
    md_text = re.sub(r'~~~mermaid\s*\n(.*?)\n~~~', save_mermaid, md_text, flags=re.DOTALL)

    md = markdown.Markdown(
        extensions=["fenced_code", "codehilite", "tables", "sane_lists", "nl2br"],
        extension_configs={
            "codehilite": {
                "guess_lang": False,
                "css_class": "codehilite",
                "linenums": False,
            }
        },
    )
    body = md.convert(md_text)

    # 恢复 mermaid 块
    def restore_mermaid(match):
        idx = int(match.group(1))
        code = mermaid_blocks[idx]
        escaped = html.escape(code)
        return '<div class="mermaid">{0}</div>'.format(escaped)

    body = re.sub(
        r'<div class="mermaid-placeholder" data-index="(\d+)"></div>',
        restore_mermaid,
        body,
    )
    return body


def convert_file(md_path):
    with open(md_path, "r", encoding="utf-8") as f:
        md_text = f.read()

    body = convert_md_to_html(md_text)
    title = os.path.splitext(os.path.basename(md_path))[0]
    pygments_css = build_pygments_css()
    html_doc = HTML_TEMPLATE.format(
        title=title,
        body=body,
        base_css=BASE_CSS,
        pygments_css=pygments_css,
    )

    html_path = os.path.splitext(md_path)[0] + ".html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_doc)
    return html_path


def collect_md_files(force=False):
    """收集所有需要转换的 md 文件。

    - 排除 README.md
    - 默认增量：同名 HTML 已存在则跳过
    - force=True 时忽略已存在 HTML，全部重新生成
    """
    result = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        # 跳过隐藏目录与依赖目录
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d != "__pycache__"]
        for name in filenames:
            if not name.lower().endswith(".md"):
                continue
            if name in EXCLUDE_FILENAMES:
                continue
            md_path = os.path.join(dirpath, name)
            html_path = os.path.splitext(md_path)[0] + ".html"
            if not force and SKIP_IF_HTML_EXISTS and os.path.exists(html_path):
                continue
            result.append(md_path)
    return result


def collect_generated_html():
    """收集所有 HTML 文件（用于清理）。"""
    result = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d != "__pycache__"]
        for name in filenames:
            if not name.lower().endswith(".html"):
                continue
            result.append(os.path.join(dirpath, name))
    return result


def clean_generated():
    files = collect_generated_html()
    if not files:
        print("没有需要清理的 HTML 文件。")
        return 0
    print("将删除 {0} 个 HTML 文件：".format(len(files)))
    for p in files:
        try:
            os.remove(p)
            print("  [DEL] {0}".format(os.path.relpath(p, ROOT)))
        except OSError as e:
            print("  [FAIL] {0} -> {1}".format(os.path.relpath(p, ROOT), e))
    print("\n清理完成。")
    return 0


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    force = "--force" in argv or "-f" in argv
    if "--clean" in argv or "-c" in argv:
        return clean_generated()
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0

    files = collect_md_files(force=force)
    if not files:
        print("没有需要转换的 Markdown 文件。")
        return 0

    mode = "强制重生成" if force else "增量转换"
    print("模式：{0}，共 {1} 个 Markdown 文件待转换：".format(mode, len(files)))
    success = 0
    failed = []
    for md_path in files:
        try:
            html_path = convert_file(md_path)
            rel = os.path.relpath(html_path, ROOT)
            print("  [OK] {0}".format(rel))
            success += 1
        except Exception as e:  # noqa: BLE001
            rel = os.path.relpath(md_path, ROOT)
            print("  [FAIL] {0} -> {1}".format(rel, e))
            failed.append((md_path, str(e)))

    print("\n完成：成功 {0} 个，失败 {1} 个。".format(success, len(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
