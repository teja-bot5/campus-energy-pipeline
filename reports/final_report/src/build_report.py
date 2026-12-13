"""
Build the final PDF report from the editable Markdown source.

    report.md  ->  report.html  ->  Campus_Energy_Analytics_Report.pdf

Steps
1. Convert report.md to HTML (python-markdown) and apply report.css.
2. Render the cover (no header/footer) and the body (header, footer, page
   numbers) to PDF with headless Chromium (Playwright).
3. Read the body PDF to find the page of every section heading, write those
   page numbers into the table of contents, and render the body again.
4. Merge cover + body into the final PDF.

Run from the repository root (after make_figures.py):
    python reports/final_report/src/build_report.py

Requires: pip install markdown pypdf playwright  &&  python -m playwright install chromium
"""
from pathlib import Path
import re

import markdown
from pypdf import PdfReader, PdfWriter
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # reports/final_report
MD = ROOT / "report.md"
CSS = HERE / "report.css"
OUT_PDF = ROOT / "Campus_Energy_Analytics_Report.pdf"
BUILD = ROOT / "build"
BUILD.mkdir(exist_ok=True)

TITLE = "Campus Energy Use and Conservation Planning"

HEADER = f"""
<div style="width:100%; font-family:Inter,'Segoe UI',Arial,sans-serif; font-size:7.5px; color:#6b7580;
            padding:0 20mm; display:flex; justify-content:space-between; -webkit-print-color-adjust:exact;">
  <span style="font-weight:600; color:#14212e;">{TITLE}</span>
  <span>Final Analytics Report · Jan 2024 – Dec 2025</span>
</div>"""

FOOTER = """
<div style="width:100%; font-family:Inter,'Segoe UI',Arial,sans-serif; font-size:7.5px; color:#6b7580;
            padding:0 20mm; display:flex; justify-content:space-between;">
  <span>Project UC01 · Campus energy data pipeline</span>
  <span>Page <span class="pageNumber" style="font-weight:600; color:#14212e;"></span></span>
</div>"""


def split_source(text: str):
    """Return (cover_html, body_markdown). Drops YAML front matter."""
    text = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S)
    m = re.search(r'<section class="cover".*?</section>', text, flags=re.S)
    cover = m.group(0) if m else ""
    body = text.replace(cover, "")
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    return cover, body


def md_to_html(body_md: str) -> str:
    return markdown.markdown(body_md, extensions=["tables", "fenced_code", "attr_list", "md_in_html", "sane_lists"])


def headings(html: str):
    return re.findall(r"<h1[^>]*>(.*?)</h1>", html)


def toc_html(items, pages=None):
    rows = []
    for i, h in enumerate(items):
        num, _, name = h.partition(". ")
        pg = pages.get(h, "") if pages else ""
        rows.append(f'<li><span class="toc-num">{num}</span><span class="toc-name">{name}</span>'
                    f'<span class="toc-dots"></span><span class="toc-pg">{pg}</span></li>')
    return ('<section class="toc"><h2 class="toc-title">Contents</h2><ol>' + "".join(rows) + "</ol>"
            '<div class="toc-figs"><h3>Figures</h3><ol>' + FIG_LIST + "</ol></div></section>")


FIG_LIST = ""


def page_doc(inner: str, cls: str = "") -> str:
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{TITLE}</title>'
            f'<link rel="stylesheet" href="{CSS.as_uri()}"></head><body class="{cls}">{inner}</body></html>')


def render(page, html: str, pdf: Path, header: bool):
    tmp = ROOT / "_render.html"           # in ROOT so relative figure paths resolve
    tmp.write_text(html, encoding="utf-8")
    page.goto(tmp.as_uri())
    page.wait_for_load_state("networkidle")
    page.pdf(path=str(pdf), format="A4", print_background=True, prefer_css_page_size=True,
             display_header_footer=header, header_template=HEADER if header else "<span></span>",
             footer_template=FOOTER if header else "<span></span>",
             margin={"top": "22mm", "bottom": "20mm", "left": "20mm", "right": "20mm"} if header
             else {"top": "0", "bottom": "0", "left": "0", "right": "0"})
    tmp.unlink()


def find_pages(pdf: Path, items):
    reader = PdfReader(str(pdf))
    texts = [" ".join((p.extract_text() or "").split()) for p in reader.pages]
    found = {}
    for h in items:
        plain = re.sub(r"<.*?>", "", h).replace("&amp;", "&")
        for i, t in enumerate(texts):
            if "Contents" in t[:200]:
                continue
            if plain in t:
                found[h] = i + 1
                break
    return found


def main():
    global FIG_LIST
    cover, body_md = split_source(MD.read_text(encoding="utf-8"))
    body = md_to_html(body_md)
    alts = re.findall(r'<img[^>]*alt="([^"]+)"', body)
    FIG_LIST = "".join(f"<li><b>Figure {i}.</b> {t}</li>" for i, t in enumerate(alts, 1))
    items = headings(body)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        render(page, page_doc(cover, "cover-page"), BUILD / "cover.pdf", header=False)

        first = page_doc(body.replace("<p>[[TOC]]</p>", toc_html(items)))
        render(page, first, BUILD / "body.pdf", header=True)
        pages = find_pages(BUILD / "body.pdf", items)
        final_body = page_doc(body.replace("<p>[[TOC]]</p>", toc_html(items, pages)))
        (ROOT / "report.html").write_text(final_body.replace(CSS.as_uri(), "src/report.css"), encoding="utf-8")
        render(page, final_body, BUILD / "body.pdf", header=True)
        browser.close()

    missing = [h for h in items if h not in pages]
    if missing:
        print("WARNING: TOC page not found for", missing)

    w = PdfWriter()
    for f in (BUILD / "cover.pdf", BUILD / "body.pdf"):
        for pg in PdfReader(str(f)).pages:
            w.add_page(pg)
    w.add_metadata({"/Title": TITLE + " — Final Data Analytics and Visualization Report",
                    "/Subject": "Campus electricity analysis, Jan 2024 – Dec 2025"})
    with open(OUT_PDF, "wb") as fh:
        w.write(fh)
    print("wrote", OUT_PDF, "pages:", len(PdfReader(str(OUT_PDF)).pages))


if __name__ == "__main__":
    main()

