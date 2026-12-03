"""Build the DocuMind report PDF: cover + body with an exact table of contents."""
import html
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from pypdf import PdfReader, PdfWriter

HERE = Path(__file__).resolve().parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = Path(sys.argv[1])


def print_pdf(src: Path, dst: Path) -> None:
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
         "--run-all-compositor-stages-before-draw", "--virtual-time-budget=8000",
         f"--print-to-pdf={dst}", src.as_uri()],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def headings(body: str) -> list[tuple[int, str, str]]:
    found = []
    for level, inner in re.findall(r"<h([12])>(.*?)</h\1>", body, flags=re.S):
        num = re.search(r'<span class="num">(.*?)</span>', inner)
        title = re.sub(r"<[^>]+>", "", re.sub(r'<span class="num">.*?</span>', "", inner))
        found.append((int(level), num.group(1) if num else "", html.unescape(title).strip()))
    return [h for h in found if h[2] not in ("Résumé", "Table des matières")]


def squash(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)  # font ligatures (fi, ffi) -> letters
    return re.sub(r"\s+", "", text).replace("’", "'").lower()


def toc_html(entries, pages) -> str:
    rows = []
    for (level, num, title), page in zip(entries, pages, strict=True):
        cls = "lvl1" if level == 1 else "lvl2"
        rows.append(f'<div class="entry {cls}"><span class="t"><span class="n">{html.escape(num)}</span>'
                    f'{html.escape(title)}</span><span class="dots"></span>'
                    f'<span class="p">{page}</span></div>')
    return "\n".join(rows)


def locate(pdf: Path, entries) -> list[int]:
    texts = [squash(p.extract_text() or "") for p in PdfReader(str(pdf)).pages]
    start = next(i for i, t in enumerate(texts) if "tabledesmatières" in t) + 1
    while start < len(texts) and "tabledesmatières" in texts[start]:
        start += 1
    # Skip TOC continuation pages (they list every title).
    while start < len(texts) and squash("1Introduction") not in texts[start]:
        start += 1
    pages, cursor = [], start
    for _, num, title in entries:
        key = squash(num + title)
        for i in range(cursor, len(texts)):
            if key in texts[i]:
                pages.append(i + 1)
                cursor = i
                break
        else:
            pages.append("?")
            print("not found:", num, title)
    return pages


body = (HERE / "body.html").read_text(encoding="utf-8")
entries = headings(body)
pages = ["00"] * len(entries)
for attempt in range(3):
    staged = HERE / "body.built.html"
    staged.write_text(body.replace("{{TOC}}", toc_html(entries, pages)), encoding="utf-8")
    print_pdf(staged, HERE / "body.pdf")
    new = locate(HERE / "body.pdf", entries)
    print(f"pass {attempt + 1}: {len(PdfReader(str(HERE / 'body.pdf')).pages)} body pages")
    if new == pages:
        break
    pages = new

print_pdf(HERE / "cover.html", HERE / "cover.pdf")
writer = PdfWriter()
for part in ("cover.pdf", "body.pdf"):
    for page in PdfReader(str(HERE / part)).pages:
        writer.add_page(page)
writer.add_metadata({"/Title": "DocuMind AI — Compte rendu de projet",
                     "/Author": "Redouane Maamri, Mouad Sekkoumi"})
with OUT.open("wb") as fh:
    writer.write(fh)
print("written", OUT, "pages:", len(PdfReader(str(OUT)).pages))
print(list(zip([e[1] or e[2] for e in entries], pages, strict=True)))
