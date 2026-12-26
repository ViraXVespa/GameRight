from pathlib import Path
from gameright.core import scenarioprofile, skillsettings


NUMBERED = (
    "First line.\n"
    "\n"
    "1. Alpha step.\n"
    "2. Beta step.\n"
    "<!-- gameright-setting:understand_web_search:start -->\n"
    "3. Governed step.\n"
    "<!-- gameright-setting:understand_web_search:end -->\n"
    "4. Delta step.\n"
    "\n"
    "Closing line.\n"
)


PARAGRAPHS = (
    "Opening paragraph.\n"
    "\n"
    "<!-- gameright-setting:understand_web_search:start -->\n"
    "Governed paragraph.\n"
    "<!-- gameright-setting:understand_web_search:end -->\n"
    "\n"
    "Closing paragraph.\n"
)


ON = {"understand_web_search": True}


OFF = {"understand_web_search": False}


def problem_of(text):
    try:
        skillsettings.setting_blocks(text, "specimen")
    except skillsettings.SettingError as exc:
        return str(exc)
    return None


def render(text, values):
    rendered, _applied = skillsettings.render_text(text, values)
    return rendered


VALUED = (
    "First line.\n"
    "\n"
    "1. Alpha step.\n"
    "<!-- gameright-setting:changelog_mode:pooled:start -->\n"
    "2. Pooled step.\n"
    "<!-- gameright-setting:changelog_mode:pooled:end -->\n"
    "<!-- gameright-setting:changelog_mode:sequential:start -->\n"
    "2. Sequential step.\n"
    "<!-- gameright-setting:changelog_mode:sequential:end -->\n"
    "<!-- gameright-setting:changelog_mode:labelled:start -->\n"
    "2. Labelled step.\n"
    "<!-- gameright-setting:changelog_mode:labelled:end -->\n"
    "3. Omega step.\n"
)


VALUED_TWO_GROUPS = VALUED + (
    "<!-- gameright-setting:changelog_mode:pooled:start -->\n"
    "Pooled tail.\n"
    "<!-- gameright-setting:changelog_mode:pooled:end -->\n"
)


def tree_with_setting(tmp, value):
    root = Path(tmp)
    block = scenarioprofile.render_block(
        "shared", "2026-12-19",
        scenarioprofile.Posture(
            "github", False, understand_web_search=value))
    (root / "SETUP_NOTES.md").write_text(
        "# Setup notes\n\n" + block + "\n", encoding="utf-8")
    return root
