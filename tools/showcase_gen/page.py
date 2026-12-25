from __future__ import annotations
import html
from .catalog import GENERATED_NOTE, GITHUB, PYPI, stamp_text
from .templates import _template


STYLE_CSS = _template("style_css.txt")


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _page(
    title: str,
    body: str,
    stamp: dict | None = None,
    *,
    stylesheet: str | None = "style.css",
    head_extra: str = "",
) -> str:
    stamp_comment = (
        f"<!-- producer: {stamp_text(stamp)} -->\n" if stamp is not None else ""
    )
    link = (
        f'<link rel="stylesheet" href="{stylesheet}">\n'
        if stylesheet is not None
        else ""
    )
    return (
        "<!DOCTYPE html>\n"
        f"{stamp_comment}"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_esc(title)}</title>\n"
        f"{link}{head_extra}</head>\n<body>\n"
        f"{body}\n</body>\n</html>\n"
    )


def _footer(version: str) -> str:
    return (
        "<footer>\n<div class=\"wrap\">\n"
        f"<p>{GENERATED_NOTE}<br>\n"
        f"GameRight {version} · "
        f"<a href=\"{GITHUB}\">github.com/ViraXVespa/GameRight</a> · "
        f"<a href=\"{PYPI}/gameright/\">PyPI</a> · "
        f"<a href=\"{GITHUB}/blob/main/generated/catalog.md\">the full command catalog</a></p>\n"
        "</div>\n</footer>"
    )
