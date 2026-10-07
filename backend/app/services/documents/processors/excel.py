"""Excel (.xlsx via openpyxl, .xls via xlrd) through pandas.

Workbooks are read as *data*: cached cell values only. Formulas are never evaluated,
macros never run, external links are never followed, and the .xlsm format is not accepted.
"""

import logging
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.models.enums import FileType
from app.services.documents.extraction import (
    METHOD_EXCEL_XLS,
    METHOD_EXCEL_XLSX,
    ExtractionResult,
    TextBudget,
    clean_text,
    json_safe,
)
from app.services.documents.processors.base import (
    CorruptDocumentError,
    DocumentProcessor,
    PasswordProtectedError,
    guard_office_archive,
)
from app.services.documents.processors.tabular import (
    detect_header_row,
    is_blank,
    render_sheet_text,
    unique_headers,
)

logger = logging.getLogger("app.documents.excel")


def build_sheet(name: str, grid: list[list[Any]], *, truncated: bool) -> dict[str, Any]:
    """Turn a raw grid (list of row lists) into the normalised sheet structure."""
    grid = [row for row in grid if any(not is_blank(v) for v in row)]  # drop empty rows
    width = max((len(row) for row in grid), default=0)
    grid = [list(row) + [None] * (width - len(row)) for row in grid]
    used = [c for c in range(width) if any(not is_blank(row[c]) for row in grid)]  # drop empty columns
    grid = [[row[c] for c in used] for row in grid]

    header_index = detect_header_row(grid)
    if header_index is not None:
        headers = unique_headers(grid[header_index])
        body = grid[header_index + 1 :]
    else:
        headers = unique_headers([None] * len(used))
        body = grid
    rows = [{h: json_safe(v) for h, v in zip(headers, row, strict=False)} for row in body]
    return {
        "name": name,
        "header_row": None if header_index is None else header_index + 1,  # 1-based among non-empty rows
        "headers": headers,
        "rows": rows,
        "row_count": len(rows),
        "column_count": len(headers),
        "truncated": truncated,
    }


class ExcelProcessor(DocumentProcessor):
    file_types = (FileType.EXCEL,)

    def extract(self, path: Path, *, extension: str) -> ExtractionResult:
        import pandas as pd

        is_xlsx = extension.lower() == "xlsx"
        if is_xlsx:
            guard_office_archive(path, extension)  # zip bombs / macros
        engine = "openpyxl" if is_xlsx else "xlrd"
        cap = settings.EXTRACT_MAX_ROWS_PER_SHEET

        try:
            workbook = pd.ExcelFile(path, engine=engine)
        except Exception as exc:
            if "password" in str(exc).lower() or "encrypted" in str(exc).lower():
                raise PasswordProtectedError() from exc
            raise CorruptDocumentError("The spreadsheet could not be opened. It may be damaged.") from exc

        budget = TextBudget(settings.EXTRACT_MAX_TEXT_CHARS)
        sheets: list[dict[str, Any]] = []
        blocks: list[str] = []
        warnings: list[str] = []
        try:
            for sheet_name in workbook.sheet_names:
                try:
                    frame = workbook.parse(sheet_name=sheet_name, header=None, dtype=object, nrows=cap + 100)
                except Exception as exc:
                    raise CorruptDocumentError(f"Sheet '{sheet_name}' could not be read.") from exc
                grid = frame.astype(object).where(frame.notna(), None).values.tolist()
                truncated = len(frame) >= cap + 100
                sheet = build_sheet(str(sheet_name), grid, truncated=truncated)
                if sheet["row_count"] > cap:
                    sheet["rows"] = sheet["rows"][:cap]
                    sheet["row_count"] = cap
                    sheet["truncated"] = True
                if sheet["truncated"]:
                    warnings.append(f"Sheet '{sheet['name']}' was limited to its first {cap} rows.")
                sheets.append(sheet)
                blocks.append(render_sheet_text(sheet["name"], sheet["headers"], sheet["rows"], budget))
        finally:
            workbook.close()

        if budget.truncated:
            warnings.append("The extracted text was truncated because the workbook is very large.")
        return ExtractionResult(
            method=METHOD_EXCEL_XLSX if is_xlsx else METHOD_EXCEL_XLS,
            full_text=clean_text("\n\n".join(blocks)),
            sheets=sheets,
            sheet_count=len(sheets),
            metadata={
                "sheet_count": len(sheets),
                "sheet_names": [s["name"] for s in sheets],
                "total_rows": sum(s["row_count"] for s in sheets),
                "truncated": any(s["truncated"] for s in sheets) or budget.truncated,
            },
            warnings=warnings,
        )
