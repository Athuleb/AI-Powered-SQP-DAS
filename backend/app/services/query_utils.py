def like_pattern(term: str) -> str:
    """Build a `%term%` ILIKE pattern, escaping LIKE wildcards in user input.

    Use with `column.ilike(pattern, escape="\\\\")`.
    """
    escaped = term.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"
