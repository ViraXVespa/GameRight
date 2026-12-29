"""Carried language articles for the starter's language
scaffold (issue #1361). The scaffold stands article-free for
every language; a toolset that carries a language's
generalized articles supplies them here, read as an optional
import in the corpus's standing cross-toolset form: when the
toolset does not stand installed, no articles stand and the
scaffold's generic skeleton is laid down unchanged. Today
one carriage stands: the Godot toolset's GDScript articles
(`gameright.godot.articles`)."""
from __future__ import annotations


def articles_body(name: str) -> str | None:
    """The carried articles' body for a language, or None
    when no toolset carrying them stands installed."""
    if name.lower() != "gdscript":
        return None
    try:
        from gameright.godot.articles import gdscript_law_body
    except ImportError:
        return None
    return gdscript_law_body()
