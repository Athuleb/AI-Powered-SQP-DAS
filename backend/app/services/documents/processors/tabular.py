"""Shared helpers for spreadsheets and CSV: header detection, de-duplication, text rendering."""

from typing import Any

from app.services.documents.extraction import TextBudget, json_safe


def is_blank(value: Any) -> bool:
    safe = json_safe(value)
    return safe is None or (isinstance(safe, str) and not safe.strip())


def detect_header_row(rows: list[list[Any]], *, scan: int = 20) -> int | None:
    """Index of the first row that looks like column titles, or None.

    A header row has at least two filled cells, fills most of the used width, and is
    mostly text (not numbers). Rows above it (report titles, logos) are ignored.
    """
    width = max((len(row) for row in rows[:scan]), default=0)
    if width == 0:
        return None
    for index, row in enumerate(rows[:scan]):
        filled = [json_safe(v) for v in row if not is_blank(v)]
        if len(filled) < min(2, width):
            continue
        text_cells = [v for v in filled if isinstance(v, str)]
        if len(filled) >= 0.6 * width and len(text_cells) >= 0.6 * len(filled):
            return index
    return None


def unique_headers(raw: list[Any]) -> list[str]:
    headers: list[str] = []
    seen: dict[str, int] = {}
    for position, value in enumerate(raw, start=1):
        name = "" if is_blank(value) else str(json_safe(value)).strip()
        name = name or f"Column {position}"
        count = seen.get(name, 0) + 1
        seen[name] = count
        headers.append(name if count == 1 else f"{name} ({count})")
    return headers


def render_sheet_text(name: str, headers: list[str], rows: list[dict[str, Any]], budget: TextBudget) -> str:
    """Plain-text rendering of a sheet for `full_text` (``a | b | c`` per row)."""
    lines = [f"Sheet: {name}"]
    if headers:
        lines.append(" | ".join(headers))
    for row in rows:
        lines.append(" | ".join("" if row.get(h) is None else str(row.get(h)) for h in headers))
    return budget.take("\n".join(lines))
