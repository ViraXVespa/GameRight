from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path
from .notes_rel import DEFAULT_SOURCE_CONTROL, MARK_END, MARK_START, NOTES_REL, SOURCE_CONTROL_STATES, Setting


#: The settings the product declares, by recorded key.
#: A governed text may name only a setting standing
#: here (the store's laws hold it, in
#: ``gameright.core.skillsettings``); a setting joins by
#: an entry, deliberately.
SETTINGS: dict[str, Setting] = {
    "understand_web_search": Setting(
        name="understand_web_search",
        default=False,
        behaviour=(
            "an Understand facing ground it is uncertain "
            "of — a mechanism or failure class not yet "
            "solved, a cause not established, an approach "
            "with no named precedent — runs a web "
            "prior-art search as part of the step, before "
            "any design hardens; the search's returns "
            "form a packet that joins the step's inputs "
            "as collection, and the weighing stays in "
            "the Understand"
        ),
    ),
}


@dataclass(frozen=True)
class Posture:
    """A tree's recorded posture: its source-control state
    and its read-only state, and the settings the block
    carries, at their defaults when the block states
    none of them."""

    source_control: str = DEFAULT_SOURCE_CONTROL
    read_only: bool = False
    understand_web_search: bool = False


DEFAULT_POSTURE = Posture()


_SOURCE_CONTROL_RE = re.compile(r"^- source_control: (.+)$")


_READ_ONLY_RE = re.compile(r"^- read_only: (.+)$")


_UNDERSTAND_WEB_SEARCH_RE = re.compile(r"^- understand_web_search: (.+)$")


def _block_body(text: str) -> str | None:
    if MARK_START not in text or MARK_END not in text:
        return None
    return text.split(MARK_START, 1)[1].split(MARK_END, 1)[0]


def parse_posture(text: str) -> tuple[Posture, str | None]:
    """(posture, problem) for a SETUP_NOTES text: the
    block's posture keys, validated. No block — or a block
    stating neither key — is the default posture and
    no problem. A key naming a value outside its states is
    a problem in plain words, never a silent default."""
    body = _block_body(text)
    if body is None:
        return DEFAULT_POSTURE, None
    source_control = DEFAULT_SOURCE_CONTROL
    read_only = False
    understand_web_search = SETTINGS["understand_web_search"].default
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
        elif match := _UNDERSTAND_WEB_SEARCH_RE.match(line):
            value = match.group(1).strip()
            if value not in ("true", "false"):
                return DEFAULT_POSTURE, understand_web_search_problem(
                    value, flag=False
                )
            understand_web_search = value == "true"
    return Posture(
        source_control=source_control,
        read_only=read_only,
        understand_web_search=understand_web_search,
    ), None


def recorded_settings(root: Path) -> tuple[dict[str, bool], str | None]:
    """(values, problem) for a tree: every declared
    setting's recorded value, at its stated default when
    the block states nothing — the read the governed
    texts' renders run under. A block the reader cannot
    read past is a problem in plain words, as the
    posture's own read is."""
    posture, problem = recorded_posture(root)
    if problem is not None:
        return {}, problem
    return (
        {name: getattr(posture, name) for name in SETTINGS},
        None,
    )


def setting_reads(
    root: Path,
) -> tuple[dict[str, tuple[bool, bool]], str | None]:
    """(reads, problem) for a tree: every declared
    setting's (value, recorded) — the value a render
    under the tree runs with, and whether the tree's
    block states it (a serve's render record names the
    source: the tree's record, or the stated default)."""
    posture, problem = recorded_posture(root)
    if problem is not None:
        return {}, problem
    recorded: set[str] = set()
    notes = root / NOTES_REL
    if notes.is_file():
        body = _block_body(
            notes.read_text(encoding="utf-8", errors="replace")
        )
        if body is not None:
            for line in body.splitlines():
                for name in SETTINGS:
                    if re.match(rf"^- {name}: ", line):
                        recorded.add(name)
    return (
        {
            name: (getattr(posture, name), name in recorded)
            for name in SETTINGS
        },
        None,
    )


def recorded_posture(root: Path) -> tuple[Posture, str | None]:
    """(posture, problem) for a tree: the posture its
    SETUP_NOTES block records, at the defaults when the
    block states neither key (or no block stands)."""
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


def understand_web_search_problem(value: str, *, flag: bool) -> str:
    """The plain-words refusal for an understand_web_search
    value that is neither true nor false."""
    if flag:
        return (
            f"--understand-web-search {value!r} names no state "
            "for the setting. The setting is true ("
            + SETTINGS["understand_web_search"].behaviour
            + ") or false (the Understand's text carries no "
            "search step). Name one, or omit "
            "--understand-web-search to keep the recorded "
            "state. Nothing was written."
        )
    return (
        f"{NOTES_REL} records understand_web_search {value!r}, "
        "which is neither true nor false. The record is the "
        "tools' data, so nothing is read past it: fix the "
        "gameright-scenario block by hand, or re-run "
        "`gameright setup starter --understand-web-search "
        "<true|false>` to record a state."
    )
