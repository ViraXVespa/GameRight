from __future__ import annotations
from .department_pages import _department_pages
from .floor import _floor_page
from .signaling import _signaling_page
from .stories import _facepalm_story_page, _signaling_story_page, _words_story_page


def render_site(
    groups: list[dict],
    framing: dict,
    examples: dict[str, str],
    version: str,
    stamp: dict | None = None,
) -> dict[str, str]:
    """{relative path: content} for the whole site, deterministically."""
    departments = framing["departments"]
    framing_commands = framing["commands"]
    situations = {s["n"]: s for s in framing["situations"]}
    files: dict[str, str] = {}
    _department_pages(
        groups, departments, framing_commands, situations, examples, version, stamp, files
    )

    # --- the floor (index) -------------------------------------------------
    _floor_page(groups, framing, departments, framing_commands, version, stamp, files)


    # The signaling demo (issues #953, #962): the page shell, under
    # signaling/ so the floor's own pages are untouched. The shell
    # fetches the live journal at view time; the generator renders
    # no feed for it.
    files["signaling/index.html"] = _signaling_page(stamp)
    files["signaling/story.html"] = _signaling_story_page(stamp)
    files["signaling/words.html"] = _words_story_page(stamp)
    files["signaling/facepalm.html"] = _facepalm_story_page(stamp)
    return files
