"""``gameright setup proof``: the setup proof record (issue #539).

The Author's rule: GameRight must not churn extra tokens
re-running setup steps that are already proved. The closing
checks (docs/adopting.md, "Check your adoption") are
deterministic functions of what they read, so a verdict can
stand while its inputs stand. This command keeps that
standing in the setup record itself — a machine-kept block
inside ``SETUP_NOTES.md``, between the
``gameright-proof`` markers, the way the starter keeps its
own section of ``AGENTS.md``.

Each recorded step carries its verdict (the check's own
RESULT line and exit code), the instant it ran, and an
**input fingerprint**: a SHA-256 over a canonical
serialisation of exactly what that check reads, grouped so
a stale step names the group that changed. The installed
gameright version is an input to every step — a version
change invalidates the whole record. ``--check`` recomputes
the fingerprints *without running any check* and renders
per step:

- **PROVED** — fingerprint unchanged and the recorded
  verdict was healthy (RESULT PASS or INFO): skip it.
- **STALE** — an input group changed; the render names it.
- **FAILED** — the recorded verdict was a failure: a
  failure is never skipped, however fresh.
- **UNRECORDED** — no verdict stands for the step.
- **EXCLUDED** — the step is never skipped, by name:
  ``prove deps`` (its subject is this machine's installed
  program set — no tree fingerprint can stand for it) and
  the step-2 lookups ``look xref`` / ``look context``
  (their argument is the session's own choice each time).
- **ABSENT** — the step's command is not in this install.

``--record`` runs only the STALE, FAILED and UNRECORDED
steps (through the CLI itself, the starter's ``_run_cli``
path) and rewrites the block; PROVED steps are never
re-run. The per-step input sets are defined once, in
``STEP_INPUTS`` below, and docs/adopting.md's closing
section states the same table — the two are the one
definition in its two homes (code and prose), and the
tests pin the code half.

The closing set follows the tree's scenario (issue
#556): the profile recorded in SETUP_NOTES.md's
``gameright-scenario`` block (scenarioprofile.py). The
shared profile's set adds the coordination verification
steps — ``status claims-check``, ``status
decisions-check``, ``status gates-check`` — as EXCLUDED
steps: their subject is the coordination state as it
stands when they run, not a fixed tree input set, so
they are re-run every session and never fingerprinted.
A solo tree's set is the working core's alone, and a
tree with no recorded scenario renders exactly the set
above. Changing the profile re-opens exactly the
affected steps: the fingerprinted steps' inputs do not
include the profile, so their verdicts stand across a
change; the added steps stand owed, the dropped steps
take no part.
"""
from __future__ import annotations

import hashlib
import re
import subprocess
from datetime import datetime
from pathlib import Path

from . import __version__, deps, scenarioprofile
from .found import _git, _missing_root, _root, code_roots

NOTES_REL = "SETUP_NOTES.md"
MARK_START = "<!-- gameright-proof:start -->"
MARK_END = "<!-- gameright-proof:end -->"

# The closing checks (docs/adopting.md, "Check your
# adoption"), as (step id, argv, input-set key). The argv
# carries the documented flags; `--root` is appended at
# dispatch when the command declares one.
STEPS: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("prove contracts", ("prove", "contracts"), "registry"),
    ("prove gd-load", ("prove", "gd-load", "--all"), "gd-load"),
    ("doc changelog next", ("doc", "changelog", "next"), "changelog"),
    ("prove load-graph", ("prove", "load-graph"), "load-graph"),
    ("doc code-map check", ("doc", "code-map", "check"), "code-map"),
    ("shot flows", ("shot", "flows"), "flows"),
    ("shot gaps", ("shot", "gaps"), "gaps"),
)

# Steps that are never skipped, by name, with the reason
# the docs state. They are part of the closing set; the
# proof record carries the exclusion so a reader of the
# record alone sees the whole set and its disposition.
EXCLUDED: tuple[tuple[str, str], ...] = (
    (
        "prove deps",
        "its subject is this machine's installed program set — "
        "fingerprinting it would mean probing every program, "
        "which is the check itself; always re-run",
    ),
    (
        "look xref",
        "its argument is a name from the session's own code, "
        "chosen per session — there is no fixed input set to "
        "fingerprint; always re-run",
    ),
    (
        "look context",
        "its argument is a keyword the session chooses — "
        "there is no fixed input set to fingerprint; "
        "always re-run",
    ),
)


def closing_excluded(
    scenario_name: str | None,
) -> tuple[tuple[str, str], ...]:
    """The closing set's never-skipped steps for a tree
    serving ``scenario_name`` (issue #556): the standing
    exclusions, plus the recorded profile's own additions
    — the shared profile's coordination verification
    steps. A solo tree and a tree with no recorded
    scenario carry the standing set alone."""
    if scenario_name is None:
        return EXCLUDED
    return EXCLUDED + scenarioprofile.PROFILES[scenario_name].closing_extra

# The code-map check's live-file suffixes (gameright.doc's
# FILE_SUFFIXES, mirrored: core does not import the doc
# toolset — the same kept-local arrangement as the
# starter's routed-ref extraction).
CODE_SUFFIXES = (
    ".gd", ".tscn", ".json", ".py", ".html", ".cfg", ".yml", ".yaml",
)

FLOWS_REL = "tools/data/shot-flows"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _files_hash(root: Path, paths: list[Path]) -> str:
    """One input group's fingerprint: sorted relative
    paths, each path and its bytes NUL-separated."""
    h = hashlib.sha256()
    for path in sorted(paths, key=lambda p: p.relative_to(root).as_posix()):
        h.update(path.relative_to(root).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(path.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def _walk_files(root: Path, folder: Path, suffixes: tuple[str, ...]) -> list[Path]:
    if not folder.is_dir():
        return []
    found = []
    for path in folder.rglob("*"):
        if ".git" in path.parts:
            continue
        if path.is_file() and path.suffix in suffixes:
            found.append(path)
    return found


def _godot_version() -> str:
    """The host Godot version string, resolved through the
    deps system's shared finder (the manifest's env var,
    PATH, pinned home install — the resolution the gates
    themselves use); "absent" when no Godot resolves. A
    version probe only — the gd-load check is not run."""
    exe = deps.find_program("godot")
    if exe is None:
        return "absent"
    try:
        proc = subprocess.run(
            [str(exe), "--version"], capture_output=True, text=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError):
        return "absent"
    line = (proc.stdout or "").strip().splitlines()
    return line[0].strip() if line else "absent"


def _git_tags(root: Path) -> str:
    code, out, _ = _git(root, "tag", "--list", timeout=30)
    if code != 0:
        return "no-git"
    return "\n".join(sorted(out.split()))


def input_groups(root: Path, key: str, registry) -> list[tuple[str, str]]:
    """One step's input groups: (name, group hash) in a
    stable order. The group names are the words the STALE
    render names, and the words the docs' table uses."""
    if key == "registry":
        ids = sorted(f"{c.group} {c.name}" for c in registry.commands())
        return [("the installed command registry", _sha("\n".join(ids)))]
    if key == "gd-load":
        groups = []
        project = root / "project.godot"
        groups.append((
            "project.godot",
            _files_hash(root, [project] if project.is_file() else []),
        ))
        groups.append((
            "the .gd files",
            _files_hash(root, _walk_files(root, root, (".gd",))),
        ))
        groups.append(("the Godot program version", _sha(_godot_version())))
        return groups
    if key == "changelog":
        changelog = root / "CHANGELOG.md"
        unreleased = root / "changelog" / "unreleased"
        entries = (
            sorted(p for p in unreleased.iterdir() if p.is_file())
            if unreleased.is_dir() else []
        )
        return [
            ("CHANGELOG.md", _files_hash(
                root, [changelog] if changelog.is_file() else [])),
            ("the unreleased entries", _files_hash(root, entries)),
            ("the git tags", _sha(_git_tags(root))),
        ]
    if key == "load-graph":
        groups = []
        routes = root / "design" / "routes.yaml"
        groups.append((
            "design/routes.yaml",
            _files_hash(root, [routes] if routes.is_file() else []),
        ))
        for folder in ("design", "protocol", "docs"):
            groups.append((
                f"the {folder}/ docs",
                _files_hash(root, _walk_files(root, root / folder, (".md",))),
            ))
        return groups
    if key == "code-map":
        map_file = root / "design" / "code-map.md"
        roots, _problem = code_roots(root)
        universe: list[Path] = []
        for rel in roots:
            universe.extend(_walk_files(root, root / rel, CODE_SUFFIXES))
        return [
            ("design/code-map.md", _files_hash(
                root, [map_file] if map_file.is_file() else [])),
            ("the code files under the code roots",
             _files_hash(root, universe)),
        ]
    if key in ("flows", "gaps"):
        folder = root / FLOWS_REL
        all_json = (
            sorted(p for p in folder.glob("*.json")) if folder.is_dir() else []
        )
        flows = [p for p in all_json if p.name != "states.json"]
        states = [p for p in all_json if p.name == "states.json"]
        if key == "flows":
            return [("the shot-flow files", _files_hash(root, flows))]
        return [
            ("states.json", _files_hash(root, states)),
            ("the shot-flow files", _files_hash(root, flows)),
        ]
    raise ValueError(f"unknown input set {key!r}")


def fingerprint(root: Path, key: str, registry) -> tuple[str, list[tuple[str, str]]]:
    """(step fingerprint, groups). The gameright version
    heads the serialisation: it is an input to every step,
    and its change invalidates the whole record."""
    groups = input_groups(root, key, registry)
    serial = f"gameright={__version__}\n" + "\n".join(
        f"{name}={digest}" for name, digest in groups
    )
    return _sha(serial), groups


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
            encoding="utf-8",
        )
        return
    text = notes_path.read_text(encoding="utf-8")
    if MARK_START in text and MARK_END in text:
        head, rest = text.split(MARK_START, 1)
        _old, tail = rest.split(MARK_END, 1)
        notes_path.write_text(head + block + tail, encoding="utf-8")
    else:
        notes_path.write_text(
            text.rstrip("\n") + "\n\n" + block + "\n", encoding="utf-8"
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


def proof(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup proof``."""
    args = ctx.args
    root = _root(ctx)
    if not root.is_dir():
        found = _missing_root(root, "setup proof")
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    check = bool(getattr(args, "check", False))
    record_flag = bool(getattr(args, "record", False))
    if check and record_flag:
        ctx.out.line(
            "setup proof: --check and --record are the two halves "
            "and do not combine — --check reads the record and "
            "runs nothing; --record runs the owed steps and "
            "rewrites it. Name one."
        )
        return "FAIL", {"error": "check-and-record"}
    scenario_name, scenario_problem = scenarioprofile.recorded_scenario(root)
    if scenario_problem:
        ctx.out.line(scenario_problem)
        return "FAIL", {"error": "scenario-unreadable"}
    excluded = closing_excluded(scenario_name)
    notes_path = root / NOTES_REL
    text = notes_path.read_text(encoding="utf-8") if notes_path.is_file() else ""
    record = parse_block(text) if text else None
    states = step_states(root, ctx.registry, record)

    if not record_flag:
        lines = _render_states(states, record, excluded, scenario_name)
        owed = [s for s in states if s["state"] in ("STALE", "FAILED", "UNRECORDED")]
        fields = {
            "scenario": scenario_name or "none",
            "proved": sum(1 for s in states if s["state"] == "PROVED"),
            "stale": sum(1 for s in states if s["state"] == "STALE"),
            "failed": sum(1 for s in states if s["state"] == "FAILED"),
            "unrecorded": sum(1 for s in states if s["state"] == "UNRECORDED"),
        }
        if owed:
            lines.append(
                "Returning sessions re-run only the steps named "
                "STALE, FAILED or UNRECORDED above — "
                "`gameright setup proof --record` runs exactly "
                "those and rewrites the record."
            )
        ctx.out.extend(lines)
        return ("INFO" if owed else "PASS"), fields

    # --record: run the owed steps through the CLI itself
    # (the starter's path), never a PROVED one.
    from .starter import _result_line, _run_cli

    owed = [s for s in states if s["state"] in ("STALE", "FAILED", "UNRECORDED")]
    if not owed:
        ctx.out.line(
            "Nothing was owed: every recorded step stands "
            "PROVED, so no check ran and the record was "
            "left untouched — nothing was re-proved."
        )
        return "PASS", {"ran": 0, "scenario": scenario_name or "none"}
    lines = []
    new_steps: dict[str, dict] = {}
    if record:
        for step_id, entry in record["steps"].items():
            if "fingerprint" in entry:
                new_steps[step_id] = entry
    ran: list[tuple[str, str, int]] = []
    for state in owed:
        argv = list(state["argv"])
        command = ctx.registry.get(argv[0], argv[1])
        if command is not None and any(a.name == "root" for a in command.args):
            argv = argv + ["--root", str(root)]
        code, out_lines = _run_cli(argv)
        verdict = _result_line(out_lines)
        ran.append((state["step"], verdict, code))
        lines.append(f"- {state['step']}: ran — {verdict} (exit {code})")
    # Fingerprints are computed after the runs, over the
    # tree as the runs left it; PROVED steps keep the
    # entries they already had.
    instant = _now()
    ran_by_step = {step: (v, c) for step, v, c in ran}
    for state in owed:
        digest, groups = fingerprint(root, state["key"], ctx.registry)
        verdict, code = ran_by_step[state["step"]]
        new_steps[state["step"]] = {
            "verdict": f"{verdict} (exit {code}) @ {instant}",
            "fingerprint": digest,
            "inputs": _inputs_text(groups),
        }
    write_block(notes_path, {
        "version": __version__,
        "recorded": instant,
        "steps": new_steps,
    }, excluded)
    lines.append(
        f"Proof record rewritten in {NOTES_REL}: {len(ran)} "
        "step(s) ran; the PROVED steps were not re-run."
    )
    unhealthy = [s for s, v, _c in ran if not _healthy(v)]
    if unhealthy:
        lines.append(
            "Recorded verdicts that are not healthy, and so "
            "will be re-run next session rather than skipped: "
            + ", ".join(unhealthy) + "."
        )
    ctx.out.extend(lines)
    return ("INFO" if unhealthy else "PASS"), {
        "ran": len(ran), "scenario": scenario_name or "none",
    }
