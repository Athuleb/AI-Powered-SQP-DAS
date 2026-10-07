"""Word (.docx) extraction with python-docx: paragraphs, headings, tables, properties."""

import logging
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.models.enums import FileType
from app.services.documents.extraction import (
    METHOD_WORD,
    ExtractionResult,
    TextBudget,
    clean_text,
    json_safe,
)
from app.services.documents.processors.base import (
    CorruptDocumentError,
    DocumentProcessor,
    guard_office_archive,
)

logger = logging.getLogger("app.documents.word")


def _heading_level(style_name: str) -> int | None:
    name = style_name.strip().lower()
    if name == "title":
        return 0
    if name.startswith("heading "):
        tail = name.removeprefix("heading ").strip()
        return int(tail) if tail.isdigit() else None
    return None


def _table_rows(table) -> list[list[str]]:
    rows: list[list[str]] = []
    for row in table.rows:
        cells: list[str] = []
        previous = None
        for cell in row.cells:
            if previous is not None and cell._tc is previous:  # merged cells repeat; keep one
                continue
            previous = cell._tc
            cells.append(clean_text(cell.text).strip())
        rows.append(cells)
    return rows


class WordProcessor(DocumentProcessor):
    file_types = (FileType.WORD,)

    def extract(self, path: Path, *, extension: str) -> ExtractionResult:
        from docx import Document as DocxDocument
        from docx.table import Table
        from docx.text.paragraph import Paragraph

        guard_office_archive(path, extension)
        try:
            document = DocxDocument(str(path))
        except Exception as exc:
            raise CorruptDocumentError("The Word document could not be opened. It may be damaged.") from exc

        budget = TextBudget(settings.EXTRACT_MAX_TEXT_CHARS)
        paragraphs: list[dict[str, Any]] = []
        tables: list[dict[str, Any]] = []
        lines: list[str] = []
        try:
            for child in document.element.body.iterchildren():
                tag = child.tag.rsplit("}", 1)[-1]
                if tag == "p":
                    paragraph = Paragraph(child, document)
                    text = clean_text(paragraph.text).strip()
                    if not text:
                        continue
                    try:
                        style = paragraph.style.name if paragraph.style is not None else ""
                    except Exception:  # unknown style ids raise KeyError in some generated files
                        style = ""
                    paragraphs.append(
                        {
                            "index": len(paragraphs) + 1,
                            "text": budget.take(text),
                            "style": style or None,
                            "heading_level": _heading_level(style),
                        }
                    )
                    lines.append(text)
                elif tag == "tbl":
                    rows = _table_rows(Table(child, document))
                    if not any(any(cell for cell in row) for row in rows):
                        continue
                    first = rows[0] if rows else []
                    has_header = len(rows) > 1 and all(first)
                    tables.append(
                        {
                            "index": len(tables) + 1,
                            "headers": first if has_header else [],
                            "rows": rows[1:] if has_header else rows,
                        }
                    )
                    lines.append("\n".join(" | ".join(row) for row in rows))
            properties = document.core_properties
            details = {
                "properties": {
                    "title": json_safe(properties.title) or None,
                    "author": json_safe(properties.author) or None,
                    "created": json_safe(properties.created),
                    "modified": json_safe(properties.modified),
                    "last_modified_by": json_safe(properties.last_modified_by) or None,
                },
                "headings": [
                    {"level": p["heading_level"], "text": p["text"]}
                    for p in paragraphs
                    if p["heading_level"] is not None
                ],
            }
        except Exception as exc:
            raise CorruptDocumentError("The Word document could not be read. It may be damaged.") from exc

        full_text = clean_text("\n".join(lines))
        warnings: list[str] = []
        truncated = len(full_text) > settings.EXTRACT_MAX_TEXT_CHARS or budget.truncated
        if truncated:
            full_text = full_text[: settings.EXTRACT_MAX_TEXT_CHARS]
            warnings.append("The extracted text was truncated because the document is very large.")
        return ExtractionResult(
            method=METHOD_WORD,
            full_text=full_text,
            paragraphs=paragraphs,
            tables=tables,
            details=details,
            metadata={
                "paragraph_count": len(paragraphs),
                "table_count": len(tables),
                "heading_count": len(details["headings"]),
                "truncated": truncated,
            },
            warnings=warnings,
        )
