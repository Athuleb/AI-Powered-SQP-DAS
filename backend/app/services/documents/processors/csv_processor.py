"""CSV files through pandas, presented like a one-sheet workbook."""

import csv
import logging
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.models.enums import FileType
from app.services.documents.extraction import (
    METHOD_CSV,
    ExtractionResult,
    TextBudget,
    clean_text,
    json_safe,
)
from app.services.documents.processors.base import CorruptDocumentError, DocumentProcessor
from app.services.documents.processors.tabular import render_sheet_text, unique_headers

logger = logging.getLogger("app.documents.csv")

_ENCODINGS = ("utf-8-sig", "cp1252", "latin-1")
_DELIMITERS = (",", ";", "\t", "|")


def _sniff_delimiter(path: Path, encoding: str) -> str:
    """Pick the delimiter that splits the first lines into the same number of columns.

    `csv.Sniffer` is fooled by decimal commas ("1,5") in semicolon files, so this
    scores each candidate by how many sample lines agree with the header's column count.
    """
    with open(path, encoding=encoding, errors="replace", newline="") as handle:
        lines = [line for line in handle.read(65536).splitlines() if line.strip()][:30]
    if not lines:
        return ","
    best, best_score = ",", (0, 0)
    for candidate in _DELIMITERS:
        parsed = [len(row) for row in csv.reader(lines, delimiter=candidate)]
        columns = parsed[0]
        if columns < 2:
            continue
        score = (sum(1 for n in parsed if n == columns), columns)
        if score > best_score:
            best, best_score = candidate, score
    return best


def _dtype_label(dtype: Any) -> str:
    kind = getattr(dtype, "kind", "O")
    return {"i": "integer", "u": "integer", "f": "number", "b": "boolean", "M": "datetime"}.get(kind, "text")


class CSVProcessor(DocumentProcessor):
    file_types = (FileType.CSV,)

    def extract(self, path: Path, *, extension: str) -> ExtractionResult:
        import pandas as pd

        cap = settings.EXTRACT_MAX_ROWS_PER_SHEET
        bad_lines = 0

        def skip_bad_line(_line):
            nonlocal bad_lines
            bad_lines += 1
            return None

        frame = None
        used_encoding = _ENCODINGS[0]
        for encoding in _ENCODINGS:
            try:
                delimiter = _sniff_delimiter(path, encoding)
                frame = pd.read_csv(
                    path,
                    sep=delimiter,
                    encoding=encoding,
                    engine="python",
                    nrows=cap + 1,
                    on_bad_lines=skip_bad_line,
                )
                used_encoding = encoding
                break
            except UnicodeDecodeError:
                continue
            except pd.errors.EmptyDataError as exc:
                raise CorruptDocumentError("The CSV file contains no data.") from exc
            except Exception as exc:
                raise CorruptDocumentError("The CSV file could not be parsed.") from exc
        if frame is None:
            raise CorruptDocumentError("The CSV file could not be decoded.")

        truncated = len(frame) > cap
        frame = frame.head(cap)
        headers = unique_headers([str(c) if not str(c).startswith("Unnamed:") else None for c in frame.columns])
        dtypes = {h: _dtype_label(t) for h, t in zip(headers, frame.dtypes, strict=False)}
        objects = frame.astype(object).where(frame.notna(), None).values.tolist()
        rows = [{h: json_safe(v) for h, v in zip(headers, row, strict=False)} for row in objects]

        sheet = {
            "name": "CSV",
            "header_row": 1,
            "headers": headers,
            "rows": rows,
            "row_count": len(rows),
            "column_count": len(headers),
            "truncated": truncated,
            "column_types": dtypes,
        }
        budget = TextBudget(settings.EXTRACT_MAX_TEXT_CHARS)
        text = render_sheet_text("CSV", headers, rows, budget)
        warnings: list[str] = []
        if truncated:
            warnings.append(f"The CSV was limited to its first {cap} rows.")
        if bad_lines:
            warnings.append(f"{bad_lines} malformed row(s) were skipped.")
        if budget.truncated:
            warnings.append("The extracted text was truncated because the file is very large.")
        return ExtractionResult(
            method=METHOD_CSV,
            full_text=clean_text(text),
            sheets=[sheet],
            sheet_count=1,
            metadata={
                "row_count": len(rows),
                "column_count": len(headers),
                "delimiter": delimiter,
                "encoding": used_encoding,
                "truncated": truncated or budget.truncated,
            },
            warnings=warnings,
        )
