from __future__ import annotations
from pathlib import Path
from .templates import _template


SIGNALING_STORY_CSS = _template("signaling_story_css.txt")


_SIGNALING_STORY_JS_TEMPLATE = _template("signaling_story_js_template.txt")


STORY_NOTES_JS = _template("story_notes_js.txt")


WORDS_NOTES_JS = _template("words_notes_js.txt")


SIGNALING_STORY_JS = _SIGNALING_STORY_JS_TEMPLATE.replace(
    "/*__NOTES__*/", STORY_NOTES_JS)

WORDS_STORY_JS = _SIGNALING_STORY_JS_TEMPLATE.replace(
    "/*__NOTES__*/", WORDS_NOTES_JS)


def _story_assets(root: Path) -> list[Path]:
    """The story page's real media, in tools/showcase/assets/.

    Binary, so the assets ride outside the text file map the
    producer-stamp check compares: main() copies them into
    site/signaling/ at generation and --check verifies their
    bytes, so a stale or missing capture fails the same check
    a stale page does.
    """
    assets = root / "tools" / "showcase" / "assets"
    if not assets.is_dir():
        return []
    return sorted(p for p in assets.iterdir() if p.is_file())
