from __future__ import annotations
from pathlib import Path
from ..flowcheck import (
    _declaration_path,
    _experiment,
    _language_homes,
    _refuse_experiment,
    language_ref,
    read_flow,
)


def _language_text(
    root: Path, step: dict, steps: list | None = None
) -> tuple[str, str]:
    """(text, problem): the step's language file's text,
    from the first home that carries it (the read proved it
    resolves; a file vanished since the read is a failed
    step, named). A language resolving to the bundled store
    home is served in its settings render (issue #1439):
    the assignment carries the one unconditional form the
    tree's recorded settings shape. The tree's own design
    home is the tree's own text and is served as written.

    ``steps`` is the run's own parsed declaration, when
    the caller runs one: the flow toggle settings
    (issue #1442) and the prove binding setting
    (issue #1443) take their values from it, over the
    tree's standing declaration, so a run serves the
    combination it was itself declared under — a
    declaration named for the run shapes its steps'
    languages, not the tree's standing one."""
    ref = language_ref(step)
    if ref is None:
        return "", "the step carries no language to assign"
    homes = _language_homes(root, ref)
    for index, home in enumerate(homes):
        if home.is_file():
            try:
                text = home.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError):
                return "", (
                    f"the step's language at {home} could "
                    "not be read as UTF-8 text — the "
                    "assignment cannot be written without it"
                )
            if index == 1 and "gameright-setting:" in text:
                from .. import skillsettings

                values, problem = skillsettings.setting_values(root)
                if problem is not None:
                    return "", problem
                if steps is not None:
                    values.update(
                        skillsettings.flow_toggle_values(steps))
                    values.update(
                        skillsettings.flow_binding_values(steps))
                text, _applied = skillsettings.render_text(text, values)
            return text, ""
    return "", (
        f"the step's language {ref!r} resolves in neither "
        "home — it stood resolved at the check and does not "
        "now; the assignment cannot be written"
    )


def _refusal(lines: list[str], fields: dict) -> tuple[str, list[str], dict, None]:
    return "FAIL", lines, fields, None
