"""Settings-governed skill texts: the render (issue #1439).

A setting is a tree's recorded behaviour toggle (the
``gameright-scenario`` block in ``SETUP_NOTES.md`` carries
them; ``gameright.core.scenarioprofile`` declares them).
The Author's rule for what a setting may do to a text:
changing a setting re-renders the texts it governs **in
place** — an agent reading a governed text reads exactly
one unconditional form, already shaped by its tree's
recorded values. The text carries no conditional branch
for the reader to evaluate (her words: "a context
nightmare"), no pointer to an alternate file, and no
trace of the form it did not take.

A governed passage stands in the stored text in its on
form, as ordinary text, delimited by markers in the
scenario block's own marker form:

    <!-- gameright-setting:understand_web_search:start -->
    <the passage, as it reads when the setting is on>
    <!-- gameright-setting:understand_web_search:end -->

This module is the render and its laws. The render
resolves a text against a tree's recorded values:

- **on** — the markers are stripped; the passage stands
  verbatim;
- **off** — the passage and its markers are removed
  whole (with one adjacent blank line, so the paragraphs
  close up), and in a numbered procedure the following
  steps renumber, so the text reads as one clean
  procedure that never carried the passage.

The laws, judged at the store's load: markers pair by
name, name a declared setting, and do not nest; a
setting governs one passage in one text; an empty
passage refuses. A text carrying no markers renders as
itself, byte for byte — the render is the identity for
every ungoverned text in the store.

Every surface that serves a governed text serves this
render — the ``doc skills`` print, the pack assembly,
the flow runners' assignment text, and the starter's
placements — under the serving tree's recorded values,
so no two surfaces can serve two forms of one text for
one tree. The serve's result fields carry the render
record (the setting, the value served, and its source:
the tree's record, or the stated default) the way a
pack load's fields carry its configuration: the
configuration a serve ran under is data on the result,
never prose in the text.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from . import scenarioprofile

_MARKER_RE = re.compile(
    r"^<!-- gameright-setting:([a-z0-9_]+):(start|end) -->$"
)
_STEP_LINE = re.compile(r"^\d+\. ")


class SettingError(ValueError):
    """A governed text's setting declaration does not
    carry the declared shape."""


@dataclass(frozen=True)
class SettingBlock:
    """One governed passage in a text: the setting it
    names and the marker lines' indexes."""

    name: str
    start: int  # the start marker's line index
    end: int  # the end marker's line index


def setting_blocks(text: str, stem: str) -> list[SettingBlock]:
    """The setting blocks a text declares, in order —
    or SettingError naming why the declaration does not
    stand. ``stem`` names the text in the refusal, the
    store's own convention."""
    lines = text.splitlines()
    blocks: list[SettingBlock] = []
    open_name: str | None = None
    open_index = -1
    for index, line in enumerate(lines):
        match = _MARKER_RE.match(line.strip())
        if match is None:
            continue
        name, kind = match.group(1), match.group(2)
        if name not in scenarioprofile.SETTINGS:
            known = ", ".join(sorted(scenarioprofile.SETTINGS))
            raise SettingError(
                f"{stem}: the setting marker names {name!r}, which "
                f"is not a declared setting — the settings are: "
                f"{known}. A governed passage names a setting the "
                "product declares (scenarioprofile.SETTINGS); "
                "declare the setting there first."
            )
        if kind == "start":
            if open_name is not None:
                raise SettingError(
                    f"{stem}: the setting block for {name!r} opens "
                    f"inside the block for {open_name!r} — setting "
                    "blocks do not nest; close the standing block "
                    "before opening another."
                )
            if any(block.name == name for block in blocks):
                raise SettingError(
                    f"{stem}: the setting {name!r} governs two "
                    "passages in this text — one setting governs "
                    "one passage per text; state the passage in "
                    "one block."
                )
            open_name, open_index = name, index
        else:
            if open_name is None:
                raise SettingError(
                    f"{stem}: the setting block for {name!r} closes "
                    "with no block open — markers pair, a start "
                    "before its end."
                )
            if open_name != name:
                raise SettingError(
                    f"{stem}: the setting block for {open_name!r} "
                    f"is closed by {name!r}'s end marker — markers "
                    "pair by name."
                )
            if index == open_index + 1:
                raise SettingError(
                    f"{stem}: the setting block for {name!r} "
                    "carries no passage — the markers delimit the "
                    "passage the setting governs, in its on form; "
                    "an empty block governs nothing."
                )
            blocks.append(SettingBlock(name, open_index, index))
            open_name = None
    if open_name is not None:
        raise SettingError(
            f"{stem}: the setting block for {open_name!r} opens "
            "and never closes — markers pair, a start before "
            "its end."
        )
    return blocks


def check_store_texts(skills: list, variants: dict) -> None:
    """The store-wide law of the setting form, or
    SettingError: every bundled text's setting blocks
    stand in the declared shape. Called from the store's
    load, beside the refused-route guard."""
    for skill in skills:
        setting_blocks(skill.text, skill.name)
    for (name, route), skill in sorted(variants.items()):
        setting_blocks(skill.text, f"{name}.{route}")


def _renumber_steps(lines: list[str]) -> list[str]:
    """A numbered procedure's steps, renumbered in
    order from 1 — the store's own reading of a
    procedure (its numbered paragraphs are its steps),
    applied after a removal so the served text reads as
    one clean procedure."""
    out: list[str] = []
    number = 0
    for line in lines:
        if _STEP_LINE.match(line):
            number += 1
            line = _STEP_LINE.sub(f"{number}. ", line, count=1)
        out.append(line)
    return out


def render_text(
    text: str, values: dict[str, bool]
) -> tuple[str, list[tuple[str, bool]]]:
    """(rendered text, applied) for one text under a
    tree's recorded setting values: each governed
    passage resolved by its setting's value (a value the
    mapping does not carry takes the setting's stated
    default), and ``applied`` naming each (setting,
    value) the render resolved, in text order. A text
    with no blocks renders as itself, byte for byte."""
    blocks = setting_blocks(text, "the text")
    if not blocks:
        return text, []
    resolved: dict[str, bool] = {}
    applied: list[tuple[str, bool]] = []
    for block in blocks:
        value = values.get(
            block.name, scenarioprofile.SETTINGS[block.name].default
        )
        resolved[block.name] = value
        applied.append((block.name, value))
    lines = text.split("\n")
    removed = False
    # Resolve from the last block backwards, so the
    # standing blocks' line indexes stay true.
    for block in reversed(blocks):
        if resolved[block.name]:
            del lines[block.end]
            del lines[block.start]
        else:
            removed = True
            start, end = block.start, block.end + 1
            if end < len(lines) and not lines[end].strip():
                end += 1  # one adjacent blank line closes up
            elif start > 0 and not lines[start - 1].strip():
                start -= 1
            del lines[start:end]
    if removed:
        lines = _renumber_steps(lines)
    return "\n".join(lines), applied


def setting_values(root: Path) -> tuple[dict[str, bool], str | None]:
    """(values, problem) for a tree: the recorded setting
    values a render under that tree runs with."""
    return scenarioprofile.recorded_settings(root)


def render_record(root: Path, applied: list[tuple[str, bool]]) -> str:
    """The render record in words, for a serve's result
    fields: each applied setting with its value and its
    source — the tree's record, or the stated default."""
    reads, _problem = scenarioprofile.setting_reads(root)
    words = []
    for name, value in applied:
        recorded = reads.get(name, (value, False))[1]
        source = "recorded" if recorded else "default"
        words.append(f"{name} {'on' if value else 'off'} ({source})")
    return "; ".join(words)
