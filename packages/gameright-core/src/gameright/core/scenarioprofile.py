"""Scenario profiles (issue #556): the usage scenario a setup serves, as data.

The Author's direction (#539, comment 7697299597): a setup
carries only what its scenario needs — a repo several people
and agents work in at once carries the coordination
machinery; a solo operator's repo carries the working core
and records the coordination layer as deliberate skips.
docs/setup.md states the two profiles' shapes; this module
is their machine home: the one definition the starter,
``setup proof`` and ``setup ci`` all read.

The profile a tree serves is recorded in ``SETUP_NOTES.md``
as data — a machine-kept block between the
``gameright-scenario`` markers, the way ``setup proof``
keeps its block in the same file — not prose alone. The
starter writes it when a run names ``--scenario``; the
tools read it back:

- the **starter**: a recorded profile supplies the run's
  defaults (its module set) until a run names another;
  naming another is the profile change — the module set
  changes with it, so the change takes the deliberate
  path every set change takes in the starter (the
  differing files are refused over; ``--force`` replaces
  them), and the block is rewritten in the run that
  lands the change.
- **``setup proof``**: the closing set follows the
  profile. The shared profile's set adds the coordination
  verification steps (``status claims-check``,
  ``status decisions-check``, ``status gates-check``) as
  EXCLUDED steps — their subject is the coordination
  state as it stands when they run (the live board, the
  registers, citations that resolve outward), not a fixed
  tree input set, so no fingerprint can stand for them
  and they are re-run every session, like ``prove deps``.
  A solo tree's set is the working core's alone: it never
  carries the coordination steps, in any state.
- **``setup ci``**: a shared tree's generated workflow
  wires the same three checks as jobs, so simultaneous
  work is checked the same way whoever lands it.

Changing the profile re-opens exactly the affected steps:
the fingerprinted steps' inputs do not include the
profile, so their verdicts stand; the steps the new
profile's set adds stand owed (EXCLUDED steps are owed
every session by construction), and the steps it drops
take no part from that run on.

A tree with no block has no profile: every reader behaves
exactly as it did before profiles existed.

The block also carries the tree's **posture** (issue
#944): two keys beside the profile, denominated in the
same record because they are the same species of fact —
the usage scenario a setup serves, along the axes the
profile does not denominate.

- ``source_control``: ``github`` (the default — board
  surfaces read and write GitHub as they always have),
  ``local-git`` (git works; the board lives outside
  GitHub, so GitHub surfaces stand down by name), or
  ``none`` (source control is off; git-purpose surfaces
  stand down by name and git plumbing degrades as it
  does on an unversioned tree).
- ``read_only``: ``true`` or ``false`` (the default).
  Under ``true``, acting surfaces take their read form
  or stand down by name (#945's read-only posture,
  sharing this home by the census's direction).

A tree with no posture keys stands at the defaults:
every reader behaves exactly as it did before the keys
existed. A block naming a value outside the states is
a problem in plain words, never a silent default — the
profile's own discipline, extended to the new keys.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

NOTES_REL = "SETUP_NOTES.md"
MARK_START = "<!-- gameright-scenario:start -->"
MARK_END = "<!-- gameright-scenario:end -->"


@dataclass(frozen=True)
class Profile:
    """One scenario profile: its starter module defaults
    and the closing-set steps it adds beyond the working
    core's set, each with the reason it is never skipped."""

    name: str
    title: str
    modules: tuple[str, ...]
    closing_extra: tuple[tuple[str, str], ...]


_COORDINATION_REASON = (
    "its subject is the coordination state as it stands "
    "when it runs — the live board, the registers, "
    "citations that resolve outward — not a fixed tree "
    "input set, so no fingerprint can stand for it; "
    "always re-run"
)

PROFILES: dict[str, Profile] = {
    "shared": Profile(
        name="shared",
        title="Shared multi-agent repo",
        modules=("sessions", "worker", "automation"),
        closing_extra=(
            ("status claims-check", _COORDINATION_REASON),
            ("status decisions-check", _COORDINATION_REASON),
            ("status gates-check", _COORDINATION_REASON),
        ),
    ),
    "solo": Profile(
        name="solo",
        title="Solo-operator repo",
        modules=(),
        closing_extra=(),
    ),
}


def profile_names() -> list[str]:
    return sorted(PROFILES)


def unknown_problem(value: str, *, flag: bool) -> str:
    """The plain-words refusal for a scenario value that
    names no profile — the starter's --scenario and a
    recorded block the tools cannot read share the words."""
    known = ", ".join(profile_names())
    if flag:
        return (
            f"--scenario {value!r} is not a scenario profile. "
            f"The profiles are: {known} — shared (several "
            "people and agents work in the repo at the same "
            "time; it carries the coordination machinery) and "
            "solo (one operator works in the repo; the lean "
            "core, the coordination layer recorded as "
            "deliberate skips). Name one, or omit --scenario "
            "to take no profile. Nothing was written."
        )
    return (
        f"{NOTES_REL} records scenario {value!r}, which is "
        f"not a scenario profile (the profiles are: {known}). "
        "The record is the tools' data, so nothing is read "
        "past it: fix the gameright-scenario block by hand, "
        "or re-run `gameright setup starter --scenario "
        "<profile>` to record a profile."
    )


# ---------------------------------------------------------------------------
# the record block
# ---------------------------------------------------------------------------

_SCENARIO_RE = re.compile(r"^- scenario: (.+)$")


def parse_scenario(text: str) -> str | None:
    """The recorded profile name in a SETUP_NOTES text, or
    None when the file carries no scenario block. The raw
    value comes back unvalidated: a block naming no profile
    is the callers' plain-words refusal, not a silent None."""
    if MARK_START not in text or MARK_END not in text:
        return None
    body = text.split(MARK_START, 1)[1].split(MARK_END, 1)[0]
    for line in body.splitlines():
        if match := _SCENARIO_RE.match(line):
            return match.group(1).strip()
    return None


def render_block(name: str | None, recorded: str, posture: "Posture | None" = None) -> str:
    lines = [
        MARK_START,
        "Kept by the tool, between these markers; the rest",
        "of this file is the project's. The scenario this",
        "setup serves, as data: the starter's module",
        "defaults, `setup proof`'s closing set and",
        "`setup ci`'s generated check set follow it. Change",
        "it by re-running `gameright setup starter",
        "--scenario <profile> --force` (the module set",
        "changes with the profile, and a set change is",
        "deliberate) — the change re-opens exactly the",
        "setup steps the new profile's set adds or drops.",
        "",
    ]
    if name is not None:
        lines.append(f"- scenario: {name}")
    lines.append(f"- recorded: {recorded}")
    if posture is not None:
        lines += [
            f"- source_control: {posture.source_control}",
            f"- read_only: {'true' if posture.read_only else 'false'}",
        ]
    lines.append(MARK_END)
    return "\n".join(lines)


def write_block(notes_path: Path, name: str | None, recorded: str,
                posture: "Posture | None" = None) -> None:
    """Write the scenario block into SETUP_NOTES.md:
    replace it between the markers when they stand, append
    it (under its heading) when the file carries none,
    create a minimal notes file when none stands — the
    proof block's write discipline, kept beside it."""
    block = render_block(name, recorded, posture)
    if not notes_path.is_file():
        notes_path.write_text(
            "# Setup notes\n\nThe setup's record of itself.\n\n"
            "## Scenario\n\n" + block + "\n",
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
            text.rstrip("\n") + "\n\n## Scenario\n\n" + block + "\n",
            encoding="utf-8", newline="\n",
        )


def recorded_scenario(root: Path) -> tuple[str | None, str | None]:
    """(profile name, problem) for a tree: the scenario its
    SETUP_NOTES records. (None, None) is a tree with no
    block — no profile, the pre-profile behaviour. A block
    naming no profile is a problem in plain words, never a
    silent default."""
    notes = root / NOTES_REL
    if not notes.is_file():
        return None, None
    value = parse_scenario(notes.read_text(encoding="utf-8", errors="replace"))
    if value is None:
        return None, None
    if value not in PROFILES:
        return None, unknown_problem(value, flag=False)
    return value, None


# ---------------------------------------------------------------------------
# the posture keys (issue #944): source_control and read_only, recorded
# in the same block — the axes the profile does not denominate.
# ---------------------------------------------------------------------------

SOURCE_CONTROL_STATES: tuple[str, ...] = ("github", "local-git", "none")
DEFAULT_SOURCE_CONTROL = "github"


@dataclass(frozen=True)
class Posture:
    """A tree's recorded posture: its source-control state
    and its read-only state, at their defaults when the
    block denominates neither."""

    source_control: str = DEFAULT_SOURCE_CONTROL
    read_only: bool = False


DEFAULT_POSTURE = Posture()

_SOURCE_CONTROL_RE = re.compile(r"^- source_control: (.+)$")
_READ_ONLY_RE = re.compile(r"^- read_only: (.+)$")


def _block_body(text: str) -> str | None:
    if MARK_START not in text or MARK_END not in text:
        return None
    return text.split(MARK_START, 1)[1].split(MARK_END, 1)[0]


def parse_posture(text: str) -> tuple[Posture, str | None]:
    """(posture, problem) for a SETUP_NOTES text: the
    block's posture keys, validated. No block — or a block
    denominating neither key — is the default posture and
    no problem. A key naming a value outside its states is
    a problem in plain words, never a silent default."""
    body = _block_body(text)
    if body is None:
        return DEFAULT_POSTURE, None
    source_control = DEFAULT_SOURCE_CONTROL
    read_only = False
    for line in body.splitlines():
        if match := _SOURCE_CONTROL_RE.match(line):
            value = match.group(1).strip()
            if value not in SOURCE_CONTROL_STATES:
                return DEFAULT_POSTURE, source_control_problem(value, flag=False)
            source_control = value
        elif match := _READ_ONLY_RE.match(line):
            value = match.group(1).strip()
            if value not in ("true", "false"):
                return DEFAULT_POSTURE, read_only_problem(value, flag=False)
            read_only = value == "true"
    return Posture(source_control=source_control, read_only=read_only), None


def recorded_posture(root: Path) -> tuple[Posture, str | None]:
    """(posture, problem) for a tree: the posture its
    SETUP_NOTES block records, at the defaults when the
    block denominates neither key (or no block stands)."""
    notes = root / NOTES_REL
    if not notes.is_file():
        return DEFAULT_POSTURE, None
    return parse_posture(notes.read_text(encoding="utf-8", errors="replace"))


def source_control_problem(value: str, *, flag: bool) -> str:
    """The plain-words refusal for a source-control value
    outside the three states — the starter's flag and a
    recorded block share the words, as the profile's
    refusal does."""
    known = ", ".join(SOURCE_CONTROL_STATES)
    if flag:
        return (
            f"--source-control {value!r} is not a source-control state. "
            f"The states are: {known} — github (the board lives on "
            "GitHub; board surfaces read and write it), local-git "
            "(git works; the board lives outside GitHub, so GitHub "
            "surfaces stand down by name) and none (source control "
            "is off; git-purpose surfaces stand down by name). "
            "Name one, or omit --source-control to keep the "
            "recorded state. Nothing was written."
        )
    return (
        f"{NOTES_REL} records source_control {value!r}, which is "
        f"not a source-control state (the states are: {known}). "
        "The record is the tools' data, so nothing is read "
        "past it: fix the gameright-scenario block by hand, "
        "or re-run `gameright setup starter --source-control "
        "<state>` to record a state."
    )


def read_only_problem(value: str, *, flag: bool) -> str:
    """The plain-words refusal for a read_only value that
    is neither true nor false."""
    if flag:
        return (
            f"--read-only {value!r} names no read-only state. "
            "The setting is true (acting surfaces take their "
            "read form or stand down by name) or false (they "
            "act). Name one, or omit --read-only to keep the "
            "recorded state. Nothing was written."
        )
    return (
        f"{NOTES_REL} records read_only {value!r}, which is "
        "neither true nor false. The record is the tools' "
        "data, so nothing is read past it: fix the "
        "gameright-scenario block by hand, or re-run "
        "`gameright setup starter --read-only <true|false>` "
        "to record a state."
    )
