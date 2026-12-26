from __future__ import annotations
import re
from datetime import datetime
from pathlib import Path
from .. import __version__, deps, scenarioprofile
from .inputs import EXCLUDED, MARK_END, MARK_START, STEPS, fingerprint


# ---------------------------------------------------------------------------
# the record block
# ---------------------------------------------------------------------------

_STEP_RE = re.compile(r"^- step: (.+)$")


_FIELD_RE = re.compile(r"^  (verdict|fingerprint|inputs|excluded): (.*)$")


def parse_block(text: str) -> dict | None:
    """The proof block's record, or None when the file
    carries no block (or no markers). Steps map to
    {verdict, fingerprint, inputs} or {excluded}."""
    if MARK_START not in text or MARK_END not in text:
        return None
    body = text.split(MARK_START, 1)[1].split(MARK_END, 1)[0]
    record: dict = {"version": "", "recorded": "", "steps": {}}
    current: dict | None = None
    for line in body.splitlines():
        if line.startswith("- gameright: "):
            record["version"] = line.removeprefix("- gameright: ").strip()
        elif line.startswith("- recorded: "):
            record["recorded"] = line.removeprefix("- recorded: ").strip()
        elif match := _STEP_RE.match(line):
            current = {}
            record["steps"][match.group(1)] = current
        elif current is not None and (match := _FIELD_RE.match(line)):
            current[match.group(1)] = match.group(2)
    return record


def render_block(
    record: dict,
    excluded: tuple[tuple[str, str], ...] = EXCLUDED,
) -> str:
    lines = [
        MARK_START,
        "## Proof record — machine-kept by `gameright setup proof`",
        "",
        "Kept by the tool, between these markers; the rest of",
        "this file is the project's. `--check` reads it",
        "without running any check; `--record` re-runs only",
        "the steps whose inputs changed (or whose verdict",
        "failed) and rewrites this block. The step set and",
        "the exclusions are docs/adopting.md's closing set.",
        "",
        f"- gameright: {record['version']}",
        f"- recorded: {record['recorded']}",
        "",
    ]
    for step_id, _argv, _key in STEPS:
        entry = record["steps"].get(step_id)
        if entry is None:
            continue
        lines.append(f"- step: {step_id}")
        lines.append(f"  verdict: {entry['verdict']}")
        lines.append(f"  fingerprint: {entry['fingerprint']}")
        lines.append(f"  inputs: {entry['inputs']}")
    for step_id, reason in excluded:
        lines.append(f"- step: {step_id}")
        lines.append(f"  excluded: {reason}")
    lines.append(MARK_END)
    return "\n".join(lines)


def write_block(
    notes_path: Path,
    record: dict,
    excluded: tuple[tuple[str, str], ...] = EXCLUDED,
) -> None:
    """Rewrite the block between the markers; append it
    when the file carries none; create a minimal record
    file when none stands."""
    block = render_block(record, excluded)
    if not notes_path.is_file():
        notes_path.write_text(
            "# Setup notes\n\nThe setup's record of itself.\n\n"
            + block + "\n",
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
            text.rstrip("\n") + "\n\n" + block + "\n",
            encoding="utf-8", newline="\n",
        )


# ---------------------------------------------------------------------------
# states
# ---------------------------------------------------------------------------

def _healthy(verdict: str) -> bool:
    return verdict.startswith("RESULT PASS") or verdict.startswith("RESULT INFO")


def step_states(root: Path, registry, record: dict | None) -> list[dict]:
    """Each closing step's state against the tree as it
    stands. A step whose command this install does not
    carry is ABSENT and takes no part."""
    known = {(c.group, c.name) for c in registry.commands()}
    states = []
    for step_id, argv, key in STEPS:
        command = (argv[0], argv[1])
        state: dict = {"step": step_id, "argv": argv, "key": key}
        if command not in known:
            state["state"] = "ABSENT"
            states.append(state)
            continue
        digest, groups = fingerprint(root, key, registry)
        state["fingerprint"] = digest
        state["groups"] = groups
        entry = (record or {}).get("steps", {}).get(step_id)
        if entry is None or "fingerprint" not in entry:
            state["state"] = "UNRECORDED"
        elif (record or {}).get("version", "") != __version__:
            state["state"] = "STALE"
            state["changed"] = [
                f"the gameright version ({record.get('version', '?')} "
                f"→ {__version__} — an input to every step)"
            ]
        elif entry["fingerprint"] != digest:
            old = dict(_parse_inputs(entry.get("inputs", "")))
            state["state"] = "STALE"
            state["changed"] = [
                name for name, g in groups if old.get(name) != g[:12]
            ] or ["the input set"]
        elif not _healthy(entry.get("verdict", "")):
            state["state"] = "FAILED"
            state["verdict"] = entry["verdict"]
        else:
            state["state"] = "PROVED"
            state["verdict"] = entry["verdict"]
        states.append(state)
    return states


def _parse_inputs(text: str) -> list[tuple[str, str]]:
    pairs = []
    for part in text.split("; "):
        if "=" in part:
            name, _, digest = part.rpartition("=")
            pairs.append((name, digest))
    return pairs


def _inputs_text(groups: list[tuple[str, str]]) -> str:
    return "; ".join(f"{name}={digest[:12]}" for name, digest in groups)


# ---------------------------------------------------------------------------
# the command
# ---------------------------------------------------------------------------

def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _render_states(
    states: list[dict],
    record: dict | None,
    excluded: tuple[tuple[str, str], ...] = EXCLUDED,
    scenario_name: str | None = None,
) -> list[str]:
    lines = []
    if record is None:
        lines.append(
            "No proof block stands in SETUP_NOTES.md — nothing "
            "is recorded yet."
        )
    else:
        lines.append(
            f"Proof record: gameright {record.get('version', '?')}, "
            f"recorded {record.get('recorded', '?')}."
        )
    if scenario_name is not None:
        lines.append(
            f"Scenario: the {scenario_name} profile is recorded "
            "in SETUP_NOTES.md — the closing set below is that "
            "profile's."
        )
    for state in states:
        step = state["step"]
        kind = state["state"]
        if kind == "PROVED":
            lines.append(f"- {step}: PROVED — {state['verdict']} (inputs unchanged; skip)")
        elif kind == "STALE":
            changed = ", ".join(state["changed"])
            lines.append(
                f"- {step}: STALE — inputs changed: {changed}; "
                f"re-run: gameright {' '.join(state['argv'])}"
            )
        elif kind == "FAILED":
            lines.append(
                f"- {step}: FAILED — recorded verdict: {state['verdict']}; "
                "a failure is never skipped; re-run: "
                f"gameright {' '.join(state['argv'])}"
            )
        elif kind == "UNRECORDED":
            lines.append(
                f"- {step}: UNRECORDED — no verdict stands; run it "
                "(gameright setup proof --record runs every owed step)"
            )
        elif kind == "ABSENT":
            lines.append(
                f"- {step}: ABSENT — this install carries no such "
                "command; the step takes no part"
            )
    for step_id, reason in excluded:
        lines.append(f"- {step_id}: EXCLUDED — {reason}")
    return lines
