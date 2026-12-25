def escape_like(value: str) -> str:
    """Escape LIKE wildcards so user text is matched literally (use escape='\\')."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
