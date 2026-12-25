from __future__ import annotations
from pathlib import Path
from .page import _footer, _page
from .story_assets import SIGNALING_STORY_CSS, SIGNALING_STORY_JS, WORDS_STORY_JS, _SIGNALING_STORY_JS_TEMPLATE
from .templates import _template


def _signaling_story_page(stamp: dict | None) -> str:
    fragment = (Path(__file__).resolve().parents[1] / "showcase" /
                "signaling-story.html").read_text(encoding="utf-8")
    version = stamp["gameright"] if stamp else "unknown"
    body = (fragment.rstrip() + "\n" + SIGNALING_STORY_JS +
            "\n" + _footer(version))
    return _page(
        "GameRight — signaling: the signal chain's story",
        body,
        stamp,
        stylesheet="../style.css",
        head_extra=f"<style>\n{SIGNALING_STORY_CSS}</style>\n",
    )



# The Author's voice colour on this page (her direction,
# 2026-12-20): magenta, #FF00FF exactly, carried as an
# override of the shared design system's --va so the
# sibling page keeps its own. Measured on this page's
# grounds at the build: 6.29:1 on coal, 6.17:1 on deep --
# under the design pass's 7:1 floor, and carried as she
# set it, unadjusted; the figures stand in the landing
# record on GR #1596.
WORDS_VOICE_CSS = ":root { --va: #FF00FF; }"


# The cautionary tale (GR #1596): the second Marketing page, a
# sibling to the signal chain's story. Its fragment stands in
# tools/showcase/words-story.html under the same generation
# discipline, and it shares the story page's design system
# (SIGNALING_STORY_CSS, the GR #1571 design pass) whole, so
# the two pages speak one design language.
def _words_story_page(stamp: dict | None) -> str:
    fragment = (Path(__file__).resolve().parents[1] / "showcase" /
                "words-story.html").read_text(encoding="utf-8")
    version = stamp["gameright"] if stamp else "unknown"
    body = (fragment.rstrip() + "\n" + WORDS_STORY_JS +
            "\n" + _footer(version))
    return _page(
        "GameRight — signaling: a cautionary tale about words",
        body,
        stamp,
        stylesheet="../style.css",
        head_extra=f"<style>\n{SIGNALING_STORY_CSS}\n{WORDS_VOICE_CSS}</style>\n",
    )


FACEPALM_NOTES_JS = _template("facepalm_notes_js.txt")


FACEPALM_STORY_JS = _SIGNALING_STORY_JS_TEMPLATE.replace(
    "/*__NOTES__*/", FACEPALM_NOTES_JS)


def _facepalm_story_page(stamp: dict | None) -> str:
    fragment = (Path(__file__).resolve().parents[1] / "showcase" /
                "facepalm-story.html").read_text(encoding="utf-8")
    version = stamp["gameright"] if stamp else "unknown"
    body = (fragment.rstrip() + "\n" + FACEPALM_STORY_JS +
            "\n" + _footer(version))
    return _page(
        "GameRight — Signaling: The Ultimate Facepalm",
        body,
        stamp,
        stylesheet="../style.css",
        head_extra=f"<style>\n{SIGNALING_STORY_CSS}</style>\n",
    )

# --------------------------------------------------------------------------
# loading + validation
# --------------------------------------------------------------------------
