from __future__ import annotations
"""Template text of the showcase pages, kept as data files in templates/."""
from pathlib import Path


def _template(name: str) -> str:
    """The template text stored in templates/<name>, byte for byte."""
    return (Path(__file__).resolve().parent / "templates" / name).read_text(
        encoding="utf-8", newline=""
    )
