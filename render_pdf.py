# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown"]
# ///
"""Render a Markdown file to an A4 PDF with headless Chrome.

Usage:  uv run render_pdf.py [input.md] [output.pdf]
Default: FINDINGS.md -> FINDINGS.pdf
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

CHROME = os.environ.get(
    "CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)

CSS = """
@page { size: A4; margin: 16mm 17mm; }
body { font: 10pt/1.38 -apple-system, "Helvetica Neue", Arial, sans-serif; color: #111; }
h1 { font-size: 16pt; margin: 0 0 6pt; }
h2 { font-size: 12pt; margin: 11pt 0 4pt; break-after: avoid; }
p { margin: 0 0 6pt; }
ul { margin: 0 0 6pt; padding-left: 15pt; }
li { margin-bottom: 2pt; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 6pt; font-size: 9.5pt; }
th, td { border: 0.5pt solid #999; padding: 2.5pt 5pt; text-align: left; }
th { background: #eee; }
code { font: 9pt Menlo, monospace; }
a { color: inherit; text-decoration: none; }
p, li, tr { break-inside: avoid; }
"""


def main() -> None:
    here = Path(__file__).resolve().parent
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "FINDINGS.md"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else src.with_suffix(".pdf")

    body = markdown.markdown(src.read_text(encoding="utf-8"), extensions=["tables"])
    html = (
        "<!doctype html><meta charset='utf-8'>"
        f"<title>{src.stem}</title><style>{CSS}</style>{body}"
    )

    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(html, encoding="utf-8")
        subprocess.run(
            [
                CHROME,
                "--headless",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={out.resolve()}",
                page.as_uri(),
            ],
            check=True,
            stderr=subprocess.DEVNULL,
        )

    pages = len(re.findall(rb"/Type\s*/Page[^s]", out.read_bytes()))
    print(f"{out} written, {pages} page(s)")


if __name__ == "__main__":
    main()
