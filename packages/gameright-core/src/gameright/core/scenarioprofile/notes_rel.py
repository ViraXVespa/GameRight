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
            "- understand_web_search: "
            + ("true" if posture.understand_web_search else "false"),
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


SOURCE_CONTROL_STATES: tuple[str, ...] = ("github", "local-git", "none")


DEFAULT_SOURCE_CONTROL = "github"


@dataclass(frozen=True)
class Setting:
    """One declared setting: its recorded key, its value
    at the default (the behaviour a tree recording
    nothing stands under), and the behaviour it governs,
    stated in the words its surfaces carry."""

    name: str
    default: bool
    behaviour: str
