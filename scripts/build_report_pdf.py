"""Build docs/report/how-frontier-models-fail.pdf from the Markdown report.

The script converts the report to HTML with pandoc, styles it in the Judge-C brand (cream #fdf8ee,
amber #D4900A, Bricolage Grotesque and DM Sans from video/fonts) and prints it with headless Chrome.
Repo-relative links become GitHub links pinned to the release tag, so they resolve from the PDF.

Usage (from the repo root, on Windows):
    python scripts/build_report_pdf.py --tag v1.2.2
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "report" / "how-frontier-models-fail.md"
OUT = SRC.with_suffix(".pdf")
FONTS = ROOT / "video" / "fonts"
REPO_URL = "https://github.com/ritchwoodj-code/judge-c"
CHROME = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
# Any link that isn't a URL or an in-page anchor is repo-relative to docs/report/.
LINK = re.compile(r"\]\((?![a-z][a-z0-9+.-]*:|#)([^)#\s]+)(#[^)\s]*)?\)")

CSS = """
@font-face { font-family: "Bricolage Grotesque"; src: url("BricolageGrotesque.ttf"); font-display: swap; }
@font-face { font-family: "DM Sans"; src: url("DMSans.ttf"); font-display: swap; }
@page { size: Letter; margin: 0.8in 0.85in; background: #fdf8ee; }
:root { --bg: #fdf8ee; --accent: #D4900A; --text: #1f1b16; --muted: #5c544a; --border: #e6dcc8; }
html { background: var(--bg); }
body { font-family: "DM Sans", sans-serif; font-size: 10.5pt; line-height: 1.55; color: var(--text);
       background: var(--bg); -webkit-print-color-adjust: exact; print-color-adjust: exact; }
h1, h2, h3 { font-family: "Bricolage Grotesque", sans-serif; letter-spacing: -0.02em; line-height: 1.15; }
h1 { font-size: 26pt; font-weight: 700; margin: 0 0 6pt; }
h2 { font-size: 15pt; font-weight: 700; margin: 22pt 0 6pt; padding-top: 6pt; border-top: 2px solid var(--accent);
     break-after: avoid; }
h3 { font-size: 12pt; font-weight: 500; margin: 14pt 0 4pt; break-after: avoid; }
p, li { orphans: 3; widows: 3; }
a { color: #8a5d06; text-decoration: none; }
code { font-family: "DM Sans", sans-serif; font-weight: 500; font-size: 0.95em; background: #f4ecd9;
       padding: 0 2pt; border-radius: 2px; }
blockquote { margin: 8pt 0; padding: 4pt 10pt; border-left: 3px solid var(--accent); color: var(--muted); }
table { border-collapse: collapse; width: 100%; margin: 8pt 0; font-size: 9.5pt; break-inside: avoid; }
th, td { border-bottom: 1px solid var(--border); padding: 3pt 6pt; text-align: left; vertical-align: top; }
th { font-weight: 500; border-bottom: 1.5px solid var(--accent); }
.meta { color: var(--muted); font-size: 9.5pt; margin-bottom: 14pt; }
"""


def pin_links(markdown: str, tag: str) -> str:
    """Point every repo-relative link at the file on GitHub at the release tag."""
    def pinned(m: re.Match) -> str:
        target = (SRC.parent / m.group(1)).resolve()
        if not target.is_relative_to(ROOT) or not target.exists():
            raise SystemExit(f"link target outside the repo or missing: {m.group(1)}")
        return f"]({REPO_URL}/blob/{tag}/{target.relative_to(ROOT).as_posix()}{m.group(2) or ''})"
    return LINK.sub(pinned, markdown)


def check_pdf(path: Path) -> None:
    """Refuse a PDF that carries a local file link or a local user path."""
    data = path.read_bytes()
    for needle in (b"file:", b"/Users/", b"\\Users\\", b"AppData"):
        if needle in data:
            path.unlink()
            raise SystemExit(f"PDF carries {needle.decode()!r}; deleted it")


def build(tag: str) -> Path:
    if not CHROME.is_file():
        raise SystemExit(f"Chrome not found at {CHROME}")
    work = Path(tempfile.mkdtemp(prefix="judgec-report-"))
    try:
        for font in ("BricolageGrotesque.ttf", "DMSans.ttf"):
            shutil.copy(FONTS / font, work / font)
        (work / "report.md").write_text(pin_links(SRC.read_text(encoding="utf-8"), tag), encoding="utf-8")
        (work / "style.css").write_text(CSS, encoding="utf-8")
        subprocess.run(["pandoc", "report.md", "-f", "gfm", "-t", "html5", "--standalone", "--css", "style.css",
                        "--metadata", "pagetitle=How frontier models fail on professional documents",
                        "-o", "report.html"], cwd=work, check=True)
        subprocess.run([str(CHROME), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--run-all-compositor-stages-before-draw", "--virtual-time-budget=10000",
                        f"--print-to-pdf={OUT}", (work / "report.html").as_uri()], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    check_pdf(OUT)
    return OUT


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", required=True, help="release tag the PDF's links point at, such as v1.2.2")
    args = ap.parse_args(argv)
    out = build(args.tag)
    print(f"wrote {out.relative_to(ROOT).as_posix()} ({out.stat().st_size} bytes), links pinned to {args.tag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
