"""Engine facts (issue #949): the engine a tree serves,
as data.

The scenario census (#945) found the portable path fully
denominated — docs/non-godot.md, the non-godot route, the
Godot toolsets as separate distributions — and exactly one
thing undenominated: the scenario system took no engine
input, the starter's game-setup path presumed Godot, and
no surface stated which engine it assumed. Engine
detection was by tree content alone, scattered as
``project.godot`` presence checks wherever a surface
needed the answer. The census's disposition: the engine
recorded as a declared fact of the tree, beside the
scenario block — this module is that record's home, in
the same machine-kept form as the platform fact
(platformfact.py, issue #946) and the scenario profile
(scenarioprofile.py, issue #556).

The fact lives in ``SETUP_NOTES.md`` as a machine-kept
block between the ``gameright-engine`` markers. The
denominated values are ``godot``, ``other`` and ``none``:

- ``godot`` — the tree is a Godot project.
- ``other`` — the tree serves an engine that is not
  Godot (Unity, Unreal, a custom engine). Declaration
  only: no tree content denominates it, so detection
  never produces it.
- ``none`` — the tree serves no engine (a tool, a
  library, a docs project).

Two reads, kept distinct:

- **The recorded engine** — the tree's declaration,
  written by the starter when a run names ``--engine``,
  and the project's to change by editing the block, the
  way the tree's other declared facts change.
- **The detected engine** — today's tree-content read:
  ``godot`` when a ``project.godot`` stands at the
  root, ``none`` when none does. Detection is the
  fallback, never the record.

``tree_engine`` is the read surfaces take: the recorded
fact when one stands, the detection when none does — so
a tree with no engine block behaves exactly as it did
before the record existed, and a surface whose behaviour
differs by engine can say which engine it took, and
whether the tree declared it or the surface detected it.
A block naming no denominated value is a problem in
plain words, never a silent default: the record is the
tools' data, and no reader reads past it.
"""
from __future__ import annotations

import re
from pathlib import Path

NOTES_REL = "SETUP_NOTES.md"
MARK_START = "<!-- gameright-engine:start -->"
MARK_END = "<!-- gameright-engine:end -->"

GODOT = "godot"
OTHER = "other"
NONE = "none"

#: The engines the product denominates. ``other`` stands
#: only when declared — detection produces ``godot`` or
#: ``none`` and nothing else.
ENGINES = (GODOT, OTHER, NONE)


def detect_engine(root: Path) -> str:
    """The engine tree content denominates: ``godot``
    when a ``project.godot`` stands at the root, ``none``
    when none does — the read every surface made for
    itself before the fact existed, in one place."""
    return GODOT if (root / "project.godot").is_file() else NONE


def unknown_problem(value: str, *, flag: bool) -> str:
    """The plain-words refusal for an engine value that
    names no denominated engine — the starter's --engine
    and a recorded block the tools cannot read share the
    words."""
    known = ", ".join(ENGINES)
    if flag:
        return (
            f"--engine {value!r} is not a denominated engine. "
            f"The engines are: {known} — godot (the tree is a "
            "Godot project), other (the tree serves an engine "
            "that is not Godot), and none (the tree serves no "
            "engine). Name one, or omit --engine to record no "
            "engine fact. Nothing was written."
        )
    return (
        f"{NOTES_REL} records engine {value!r}, which is "
        f"not a denominated engine (the engines are: {known}). "
        "The record is the tools' data, so nothing is read "
        "past it: fix the gameright-engine block by hand, "
        "or re-run `gameright setup starter --engine "
        "<engine>` to record an engine."
    )


# ---------------------------------------------------------------------------
# the record block
# ---------------------------------------------------------------------------

_ENGINE_RE = re.compile(r"^- engine: (.+)$")


def parse_engine(text: str) -> str | None:
    """The recorded engine name in a SETUP_NOTES text, or
    None when the file carries no engine block. The raw
    value comes back unvalidated: a block naming no
    denominated engine is the callers' plain-words
    refusal, not a silent None."""
    if MARK_START not in text or MARK_END not in text:
        return None
    body = text.split(MARK_START, 1)[1].split(MARK_END, 1)[0]
    for line in body.splitlines():
        if match := _ENGINE_RE.match(line):
            return match.group(1).strip()
    return None


def render_block(name: str, recorded: str) -> str:
    return "\n".join([
        MARK_START,
        "Kept by the tool, between these markers; the rest",
        "of this file is the project's. The engine this",
        "tree serves, as data: the surfaces whose behaviour",
        "differs by engine read it to say which engine they",
        "took — the recorded fact when one stands, the",
        "tree's own content (a project.godot at the root)",
        "when none does. Change it by re-running `gameright",
        "setup starter --engine <engine>`, or by editing",
        "the line below.",
        "",
        f"- engine: {name}",
        f"- recorded: {recorded}",
        MARK_END,
    ])


def write_block(notes_path: Path, name: str, recorded: str) -> None:
    """Write the engine block into SETUP_NOTES.md:
    replace it between the markers when they stand, append
    it (under its heading) when the file carries none,
    create a minimal notes file when none stands — the
    scenario block's write discipline, kept beside it."""
    block = render_block(name, recorded)
    if not notes_path.is_file():
        notes_path.write_text(
            "# Setup notes\n\nThe setup's record of itself.\n\n"
            "## Engine\n\n" + block + "\n",
            encoding="utf-8", newline="\n",
        )
        return
    text = notes_path.read_text(encoding="utf-8")
    if MARK_START in text and MARK_END in text:
        head, rest = text.split(MARK_START, 1)
        _old, tail = rest.split(MARK_END, 1)
        notes_path.write_text(head + block + tail, encoding="utf-8", newline="\n")
    else:
        notes_path.write_text(
            text.rstrip("\n") + "\n\n## Engine\n\n" + block + "\n",
            encoding="utf-8", newline="\n",
        )


def recorded_engine(root: Path) -> tuple[str | None, str | None]:
    """(engine, problem) for a tree: the engine its
    SETUP_NOTES records. (None, None) is a tree with no
    block — no declared engine, the detection's ground.
    A block naming no denominated engine is a problem in
    plain words, never a silent default."""
    notes = root / NOTES_REL
    if not notes.is_file():
        return None, None
    value = parse_engine(notes.read_text(encoding="utf-8", errors="replace"))
    if value is None:
        return None, None
    if value not in ENGINES:
        return None, unknown_problem(value, flag=False)
    return value, None


def tree_engine(root: Path) -> tuple[str, bool, str | None]:
    """(engine, declared, problem): the engine a surface
    takes for a tree — the recorded fact when one stands
    (declared True), the tree-content detection when none
    does (declared False). A block naming no denominated
    engine is a problem, and no engine comes back with
    it: the caller refuses in the problem's words rather
    than reading past the record."""
    value, problem = recorded_engine(root)
    if problem is not None:
        return NONE, False, problem
    if value is not None:
        return value, True, None
    return detect_engine(root), False, None
