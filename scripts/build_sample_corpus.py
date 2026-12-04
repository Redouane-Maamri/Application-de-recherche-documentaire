"""Build the synthetic sample corpus (data/sample/*.pdf) from Markdown sources.

Each ``data/sample/source/<name>.md`` file becomes ``data/sample/<name>.pdf``.
Pages are separated by ``<!-- pagebreak -->`` so that every fact in the
evaluation set lives on a known page. The PDF writer is dependency-free and
deterministic: the same sources always produce byte-identical PDFs.

Usage:
    python -m scripts.build_sample_corpus
"""

from __future__ import annotations

import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "data/sample/source"
OUTPUT_DIR = ROOT / "data/sample"

PAGE_BREAK = "<!-- pagebreak -->"

PAGE_WIDTH, PAGE_HEIGHT = 595, 842  # A4, in points
MARGIN = 60
BODY_SIZE, BODY_LEADING, BODY_WRAP = 11, 15, 88
H1_SIZE, H2_SIZE = 16, 13
PARAGRAPH_GAP = 6

# (font resource, size, leading, wrap width)
STYLES = {
    "h1": ("F2", H1_SIZE, 22, 60),
    "h2": ("F2", H2_SIZE, 18, 72),
    "body": ("F1", BODY_SIZE, BODY_LEADING, BODY_WRAP),
}


def _pdf_string(text: str) -> bytes:
    """Encode text as a PDF literal string (WinAnsi / cp1252)."""
    raw = text.encode("cp1252", errors="replace")
    raw = raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    return b"(" + raw + b")"


def layout_page(markdown: str) -> list[tuple[str, str]]:
    """Turn the Markdown of one page into (style, line) pairs."""
    lines: list[tuple[str, str]] = []

    for block in markdown.strip().split("\n\n"):
        for raw_line in block.strip().splitlines():
            line = raw_line.strip()
            if not line:
                continue

            if line.startswith("## "):
                style, text, indent = "h2", line[3:], ""
            elif line.startswith("# "):
                style, text, indent = "h1", line[2:], ""
            elif line.startswith("- "):
                style, text, indent = "body", "• " + line[2:], "   "
            else:
                style, text, indent = "body", line, ""

            width = STYLES[style][3]
            wrapped = textwrap.wrap(text, width=width, subsequent_indent=indent)
            lines.extend((style, part) for part in wrapped)

        lines.append(("gap", ""))

    return lines


def render_page(markdown: str, source_name: str, page_number: int) -> bytes:
    """Build the content stream of one page."""
    y = PAGE_HEIGHT - MARGIN
    ops: list[bytes] = []

    for style, text in layout_page(markdown):
        if style == "gap":
            y -= PARAGRAPH_GAP
            continue

        font, size, leading, _ = STYLES[style]
        y -= leading

        if y < MARGIN:
            raise ValueError(
                f"{source_name}: page {page_number} overflows. "
                "Shorten it or add a page break."
            )

        ops.append(
            b"BT /" + font.encode() + b" " + str(size).encode() + b" Tf "
            + f"{MARGIN} {y} Td ".encode() + _pdf_string(text) + b" Tj ET"
        )

    footer = f"Page {page_number}"
    ops.append(
        b"BT /F1 9 Tf " + f"{PAGE_WIDTH / 2 - 15:.0f} 30 Td ".encode()
        + _pdf_string(footer) + b" Tj ET"
    )

    return b"\n".join(ops)


def build_pdf(pages: list[bytes], title: str) -> bytes:
    """Assemble a minimal PDF 1.4 file from page content streams."""
    objects: list[bytes] = []

    page_count = len(pages)
    first_page_obj = 6
    kids = " ".join(f"{first_page_obj + 2 * i} 0 R" for i in range(page_count))

    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {page_count} >>".encode())
    objects.append(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>"
    )
    objects.append(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold "
        b"/Encoding /WinAnsiEncoding >>"
    )
    # Metadata strings use UTF-16BE with a byte-order mark (PDF text string).
    title_hex = ("feff" + title.encode("utf-16-be").hex()).upper()
    objects.append(
        b"<< /Title <" + title_hex.encode() + b">"
        + b" /Producer (DocuMind AI sample corpus builder) >>"
    )

    for index, content in enumerate(pages):
        content_obj = first_page_obj + 2 * index + 1
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
            f"/Contents {content_obj} 0 R >>".encode()
        )
        objects.append(
            f"<< /Length {len(content)} >>\nstream\n".encode()
            + content + b"\nendstream"
        )

    output = bytearray(b"%PDF-1.4\n")
    offsets = []

    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"

    xref_offset = len(output)
    output += f"xref\n0 {len(objects) + 1}\n".encode()
    output += b"0000000000 65535 f \n"
    for offset in offsets:
        output += f"{offset:010d} 00000 n \n".encode()

    output += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R /Info 5 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    ).encode()

    return bytes(output)


def build_document(source: Path, output_dir: Path = OUTPUT_DIR) -> Path:
    """Convert one Markdown source into a PDF and return its path."""
    markdown = source.read_text(encoding="utf-8")
    page_texts = [part for part in markdown.split(PAGE_BREAK) if part.strip()]

    title_line = next(
        (line for line in markdown.splitlines() if line.startswith("# ")),
        f"# {source.stem}",
    )

    pages = [
        render_page(text, source.name, number)
        for number, text in enumerate(page_texts, start=1)
    ]

    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / f"{source.stem}.pdf"
    pdf_path.write_bytes(build_pdf(pages, title_line[2:].strip()))

    return pdf_path


def build_corpus(
    source_dir: Path = SOURCE_DIR,
    output_dir: Path = OUTPUT_DIR,
) -> list[Path]:
    """Build every Markdown source of the sample corpus."""
    sources = sorted(source_dir.glob("*.md"))

    if not sources:
        raise FileNotFoundError(f"No Markdown sources found in {source_dir}")

    return [build_document(source, output_dir) for source in sources]


if __name__ == "__main__":
    for path in build_corpus():
        print("Built", path.relative_to(ROOT))
