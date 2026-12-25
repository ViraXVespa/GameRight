from __future__ import annotations


# ---------------------------------------------------------------------------
# the one-line rewrite — patch touches exactly one table row; docio
# (above) owns getting the text in and out with BOM/EOL preserved
# ---------------------------------------------------------------------------


def _rewrite_row_line(text: str, index: int, new_line: str) -> str:
    """Replace one line of LF text, keeping the file's trailing
    newline exactly as it was."""
    file_lines = text.splitlines(keepends=True)
    old = file_lines[index]
    ending = "\n" if old.endswith("\n") else ""
    file_lines[index] = new_line.rstrip("\r\n") + ending
    joined = "".join(file_lines)
    if text.endswith("\n") and not joined.endswith("\n"):
        joined += "\n"
    return joined
