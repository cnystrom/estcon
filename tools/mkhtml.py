#!/usr/bin/env python3
# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Turn the Markdown docs into standalone HTML pages with a little CSS.

    pip install markdown
    python3 tools/mkhtml.py docs/manual.md docs/walkthrough.md

Writes docs/manual.html and docs/walkthrough.html next to their sources.
Links to other .md docs become links to their .html pages.
(This is a documentation tool; the game itself needs only the standard library.)
"""
import html, os, re, sys
import markdown

CSS = """
body { max-width: 52em; margin: 2em auto; padding: 0 1em; font: 16px/1.55 Georgia, serif;
       color: #222; background: #fdfdfb; }
h1, h2, h3 { font-family: Helvetica, Arial, sans-serif; line-height: 1.2; color: #113; }
h1 { border-bottom: 3px solid #335; padding-bottom: .2em; }
h2 { border-bottom: 1px solid #ccd; padding-bottom: .15em; margin-top: 2em; }
pre { background: #10141c; color: #d8dee9; padding: .8em 1em; overflow-x: auto;
      font: 13.5px/1.35 "DejaVu Sans Mono", Consolas, monospace; border-radius: 4px; }
code { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: .92em;
       background: #eef; padding: 0 .2em; border-radius: 3px; }
pre code { background: none; padding: 0; font-size: inherit; }
table { border-collapse: collapse; margin: 1em 0; }
th, td { border: 1px solid #bbc; padding: .3em .6em; text-align: left; vertical-align: top; }
th { background: #e8e8f0; }
img { max-width: 100%; border: 1px solid #ccc; }
.toc { background: #f2f2f6; border: 1px solid #ddd; padding: .5em 1.5em; }
a { color: #224fa8; }
footer { margin-top: 3em; font-size: .85em; color: #666; border-top: 1px solid #ddd; padding-top: .5em; }
"""


def convert(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    title = re.search(r"^# (.+)$", text, re.M)
    title = title.group(1) if title else os.path.basename(path)
    body = markdown.markdown(text, extensions=["fenced_code", "tables", "toc", "sane_lists"],
                             output_format="html5")
    body = re.sub(r'href="([^":#]+)\.md(#[^"]*)?"', r'href="\1.html\2"', body)
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{CSS}</style>
</head>
<body>
{body}
<footer>Esterian Conquest 2.0. Public domain (Unlicense). Generated from {html.escape(os.path.basename(path))}.</footer>
</body>
</html>
"""
    out = os.path.splitext(path)[0] + ".html"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"wrote {out}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        convert(p)
