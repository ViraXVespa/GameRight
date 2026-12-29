"""The generalized GDScript articles (issue #1361), carried
as data beside this module: the demo's GDScript law with its
consumer-specific matter left behind — indent, the `:=`
limits, typed signatures and collections, warning hygiene,
placement in its general form, and the boundary on its face
(a project's own warning configuration and placement
instantiations stand apart and are never graded against
them). A consumer adopts the articles by declaration: the
starter lays them down as the project's
`protocol/language-gdscript.md` when this toolset stands
installed (the carriage reads this module as an optional
import, in core's starter)."""
from __future__ import annotations

from importlib import resources

_NAME = "gdscript-law.md"


def gdscript_law() -> str:
    """The articles document, whole."""
    base = resources.files(__package__).joinpath("data", _NAME)
    return base.read_text(encoding="utf-8")


def gdscript_law_body() -> str:
    """The articles' body — everything from the first section
    head onward, for a carrier (the starter's language doc)
    that supplies its own title and status lines."""
    text = gdscript_law()
    start = text.index("## ")
    return text[start:].rstrip() + "\n"
