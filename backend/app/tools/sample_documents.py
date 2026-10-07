"""Generate small realistic sample documents (development and tests).

    python -m app.tools.sample_documents [--out samples]

Writes a text PDF, a scanned PDF (image only, no text layer), an Excel inspection
workbook, a Word supplier response, a photographed-label PNG, a CSV, and a deliberately
corrupt PDF. They are handy for trying uploads from a phone or emulator that has no
quality documents on it.
"""

import argparse
import csv
import io
from pathlib import Path

INSPECTION_ROWS = [
    ["Part Number", "Dimension", "Specification", "Measured", "Result"],
    ["ABC-001", "Bore diameter", "10.00 ± 0.05", 10.02, "PASS"],
    ["ABC-001", "Flange thickness", "4.00 ± 0.10", 4.18, "FAIL"],
    ["ABC-002", "Overall length", "120.0 ± 0.2", 119.9, "PASS"],
]
REPORT_LINES = [
    "INSPECTION REPORT - Supplier ABC Manufacturing",
    "Part ABC-001 Valve Body   Lot 2026-10-A",
    "Bore diameter 10.02 mm   Result: PASS",
    "Flange thickness 4.18 mm   Result: FAIL",
]


def text_image(lines: list[str], *, size: int = 38):
    """A white image with black text (stands in for a scan or a photographed document)."""
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.load_default(size=size)
    image = Image.new("RGB", (1500, 140 + 90 * len(lines)), "white")
    draw = ImageDraw.Draw(image)
    for index, line in enumerate(lines):
        draw.text((50, 50 + index * 90), line, fill="black", font=font)
    return image


def make_text_pdf(pages: list[list[str]] | None = None) -> bytes:
    import pymupdf

    pages = pages or [REPORT_LINES, ["Page two: corrective action requested.", "Containment: 100% sort."]]
    document = pymupdf.open()
    for lines in pages:
        page = document.new_page()
        y = 80
        for line in lines:
            page.insert_text((60, y), line, fontsize=12)
            y += 24
    data = document.tobytes()
    document.close()
    return data


def make_scanned_pdf(lines: list[str] | None = None) -> bytes:
    """A PDF whose only content is a picture of text - no selectable text at all."""
    import pymupdf

    buffer = io.BytesIO()
    text_image(lines or REPORT_LINES).save(buffer, format="PNG")
    document = pymupdf.open()
    page = document.new_page(width=595, height=420)
    page.insert_image(page.rect, stream=buffer.getvalue())
    data = document.tobytes(deflate=True, garbage=3)
    document.close()
    return data


def make_png(lines: list[str] | None = None) -> bytes:
    buffer = io.BytesIO()
    text_image(lines or REPORT_LINES).save(buffer, format="PNG")
    return buffer.getvalue()


def make_jpeg(lines: list[str] | None = None) -> bytes:
    buffer = io.BytesIO()
    text_image(lines or REPORT_LINES).save(buffer, format="JPEG", quality=92)
    return buffer.getvalue()


def make_xlsx(sheets: dict[str, list[list]] | None = None) -> bytes:
    from openpyxl import Workbook

    sheets = sheets or {"Inspection": INSPECTION_ROWS, "Notes": [["Note"], ["Measured on CMM #3"]]}
    workbook = Workbook()
    workbook.remove(workbook.active)
    for name, rows in sheets.items():
        sheet = workbook.create_sheet(name)
        for row in rows:
            sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def make_xls(rows: list[list] | None = None) -> bytes:
    import xlwt  # development dependency: only used to build legacy .xls fixtures

    workbook = xlwt.Workbook()
    sheet = workbook.add_sheet("Inspection")
    for r, row in enumerate(rows or INSPECTION_ROWS):
        for c, value in enumerate(row):
            sheet.write(r, c, value)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def make_docx() -> bytes:
    from docx import Document

    document = Document()
    document.core_properties.author = "ABC Manufacturing"
    document.add_heading("Supplier Response - NCR 17", level=1)
    document.add_paragraph("We confirm the flange thickness deviation on lot 2026-10-A.")
    document.add_heading("Containment", level=2)
    document.add_paragraph("All stock at the supplier was sorted on 2026-10-05.")
    table = document.add_table(rows=3, cols=3)
    for r, row in enumerate([["Lot", "Qty", "Status"], ["2026-10-A", "500", "Sorted"], ["2026-10-B", "300", "Clear"]]):
        for c, value in enumerate(row):
            table.cell(r, c).text = value
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def make_csv(rows: list[list] | None = None) -> bytes:
    buffer = io.StringIO()
    csv.writer(buffer).writerows(rows or INSPECTION_ROWS)
    return buffer.getvalue().encode("utf-8")


def make_corrupt_pdf() -> bytes:
    """Starts like a PDF (so it passes upload validation) but cannot be parsed."""
    return b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog /Pages 99 0 R >>\nendobj\n" + b"\x00garbage" * 20


SAMPLES = {
    "inspection_report.pdf": make_text_pdf,
    "scanned_inspection_report.pdf": make_scanned_pdf,
    "inspection_results.xlsx": make_xlsx,
    "supplier_response.docx": make_docx,
    "label_photo.png": make_png,
    "measurements.csv": make_csv,
    "corrupted.pdf": make_corrupt_pdf,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Write sample documents for trying uploads.")
    parser.add_argument("--out", default="samples", help="output directory (default: ./samples)")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, build in SAMPLES.items():
        (out / name).write_bytes(build())
        print(f"wrote {out / name}")


if __name__ == "__main__":
    main()
