"""Report: render survey rows as plain text."""


def build_report(rows):
    """Build the report text from survey rows."""
    lines = [f"{row['name']}: {row['values']}" for row in rows]
    return "\n".join(lines)


def render_report(rows):
    """Render the report: the built text with a trailing newline."""
    return build_report(rows) + "\n"
