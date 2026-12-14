"""The shot case-runner adapter: a prove case judged by
``shot`` (issue #545, slice S3) runs its named flow through
this module.

The design's rule is composition, not a second flow system:
the protocol, the flow format and the run machinery are the
shot group's own (``protocol``, ``flows``, ``driver``); what
lives here is the thin adapter the prove family calls — flow
resolution and validation in the run's own plain words, the
launch through the driver's machinery, and the verdict in
the case runner's classes (PASS / FAIL / UNRUNNABLE). A flow
that cannot run — not found, unreadable, misshapen, no Godot
project or no Godot binary — is UNRUNNABLE, never a pass and
never a silent skip. A flow whose declared ``covers`` names
a state the tree's shot states do not declare is a FAIL: the
declaration is well-formed but its claim is false on its
face (the gaps check counts the same shape a problem).

The state side of the design (§5) is read here too, for the
coverage read: the state universe a tree declares (its
``states.json`` sources, read the way the gaps check reads
them), the skip reasons that file records, and the states
one flow stands for (the gaps check's own cover rule).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from gameright.core.found import _rel

from .driver import _ensure_imported, _preflight, _run_godot
from .flows import (
    _cfg_from_flow,
    _check_source,
    _covers_of,
    _derived_cover,
    _load_declared_json,
    _prepared_sources,
    find_states,
    flow_files,
    flow_header_error,
    flow_steps_error,
    load_flow,
)
from .protocol import FLOW_DIR, SHOT_MARK_RE, scan_output


@dataclass
class ShotCaseResult:
    """One shot case's run, in the case runner's terms: the
    verdict, the judge's evidence in one line, the run's
    output lines, and the states the flow stands for."""

    verdict: str
    detail: str
    lines: list[str] = field(default_factory=list)
    states: list[str] = field(default_factory=list)
    marks: list[str] = field(default_factory=list)


def _resolve_flow(root: Path, name: str) -> Path | None:
    """The flow file a case's ``flow:`` names, resolved the
    way ``shot flow`` resolves it: a path, or a name under
    the tree's flow dir. None when no file answers."""
    candidate = Path(name).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    if candidate.is_file():
        return candidate
    flow_path = root / FLOW_DIR / (name if name.endswith(".json") else f"{name}.json")
    return flow_path if flow_path.is_file() else None


def _load_case_flow(
    root: Path, name: str
) -> tuple[Path | None, dict | None, str]:
    """(path, data, problem): a case's flow, loaded. problem
    is plain words naming why the flow cannot run as declared
    — not found, not readable JSON, a bad header value, or
    steps that cannot run (the flow runner's own refusals)."""
    path = _resolve_flow(root, name)
    if path is None:
        known = [p.stem for p in flow_files(root)]
        return None, None, (
            f"shot flow {name!r} not found — flows here: "
            + (", ".join(known[:12]) if known else "(none)")
            + f"; a case's flow names a file under {FLOW_DIR}/"
        )
    data = load_flow(path)
    if data is None:
        return None, None, f"shot flow {path.name} is not readable JSON"
    err = flow_header_error(data)
    if err:
        return None, None, f"bad flow in {path.name}: {err}"
    err = flow_steps_error(data)
    if err:
        return None, None, f"bad flow in {path.name}: {err}"
    return path, data, ""


def flow_cover(
    root: Path, name: str
) -> tuple[list[str] | None, list[str] | None, str]:
    """(states, declared, problem): the states one flow
    stands for — its declared ``covers`` entries plus the
    cover its steps derive — and the declared entries on
    their own (the part a state-universe check judges).
    Both are None, with a plain-words problem, when the
    flow cannot be read as declared."""
    _path, data, problem = _load_case_flow(root, name)
    if problem:
        return None, None, problem
    assert data is not None
    covers = _covers_of(data)
    if covers is None:
        return None, None, f'flow {name}: "covers" is not a list'
    declared = [str(entry) for entry in covers]
    states = set(declared) | _derived_cover(data.get("steps", []))
    return sorted(states), declared, ""


def state_universe(
    root: Path,
) -> tuple[dict[str, str] | None, dict[str, str], str]:
    """(states, ignore, problem): the shot states a tree
    declares — state id -> source file, from its states.json
    sources — and that file's per-state skip reasons (state
    id -> reason, '' where the entry records none). states
    is None when the tree carries no states.json: no universe
    is declared, nothing to count. A present but unusable
    states.json is a problem, never a silent empty universe
    (the gaps check's discipline)."""
    cfg, problem, found = _load_declared_json(root, f"{FLOW_DIR}/states.json")
    if not found:
        return None, {}, ""
    if problem:
        return None, {}, problem
    assert cfg is not None
    rel = f"{FLOW_DIR}/states.json"
    if "sources" not in cfg:
        return None, {}, (
            f'{rel} has no "sources": the state read takes its '
            "sources from that list, so a states file without "
            'one names no sources to read. Rename the key to '
            '"sources" (an empty list is fine).'
        )
    sources = cfg["sources"]
    if not isinstance(sources, list) or any(
        not isinstance(s, dict) for s in sources
    ):
        return None, {}, (
            f'{rel} has a bad "sources": it must be a list of '
            'objects, each naming a "glob", a "regex" and an '
            'optional "prefix".'
        )
    problems: list[str] = []
    for i, src in enumerate(sources):
        src_problems, _rx = _check_source(src, f"states source {i + 1}")
        problems += src_problems
    if problems:
        return None, {}, "; ".join(problems)
    states = find_states(root, cfg, _prepared_sources(cfg))
    raw_ignore = cfg.get("ignore")
    ignore: dict[str, str] = {}
    if isinstance(raw_ignore, dict):
        for state, reason in raw_ignore.items():
            ignore[str(state)] = reason if isinstance(reason, str) else ""
    return states, ignore, ""


def run_shot_case(root: Path, name: str, timeout: int = 300) -> ShotCaseResult:
    """Run one shot case's flow and render its verdict: the
    flow run's own — PASS when the run answers clean (the
    protocol's assessment), FAIL when it answers with errors
    or a failed frame, or when the flow's declared covers
    names a state the tree does not declare (judged before
    any launch) — and UNRUNNABLE when the run cannot start
    or the flow cannot be read."""
    path, data, problem = _load_case_flow(root, name)
    if problem:
        return ShotCaseResult("UNRUNNABLE", problem)
    assert path is not None and data is not None
    states, declared, problem = flow_cover(root, name)
    if problem:
        return ShotCaseResult("UNRUNNABLE", problem)
    assert states is not None and declared is not None
    universe, _ignore, problem = state_universe(root)
    if problem:
        return ShotCaseResult(
            "UNRUNNABLE",
            f"the tree's shot states cannot be read: {problem}",
            states=states,
        )
    if universe is not None:
        unknown = [entry for entry in declared if entry not in universe]
        if unknown:
            return ShotCaseResult(
                "FAIL",
                f"flow {name} covers "
                + ", ".join(repr(entry) for entry in unknown)
                + ", which this tree's shot states do not "
                "declare (the states are: "
                + ", ".join(sorted(universe))
                + ") — fix the flow's covers or the states "
                f"sources in {FLOW_DIR}/states.json",
                states=states,
            )
    binary, blocked = _preflight(root, "")
    if blocked is not None:
        detail = blocked.lines[0] if blocked.lines else "the run cannot start"
        return ShotCaseResult("UNRUNNABLE", detail, states=states)
    cfg = _cfg_from_flow(data)
    cfg.steps = str(path)
    frames_dir = root / "_logs" / "shots" / path.stem
    cfg.frames_dir = str(frames_dir)
    out_png = frames_dir / "last.png"
    import_note = _ensure_imported(root, binary, timeout)
    outcome = _run_godot(root, binary, out_png, cfg, timeout)
    marks = [m.group(1) for m in SHOT_MARK_RE.finditer(outcome.output)]
    frames = sorted(
        p.name for p in frames_dir.glob("*.png") if p.name != "last.png"
    )
    lines = ([import_note] if import_note else []) + list(outcome.lines) + [
        f"frames: {len(frames)} in {_rel(root, frames_dir)}/"
    ]
    reached = ", ".join(states) if states else "none (the flow declares no covers)"
    if outcome.status == "PASS":
        return ShotCaseResult(
            "PASS",
            f"flow {path.stem} ran clean — "
            f"{outcome.fields.get('shots', 0)} SHOT line(s), "
            f"marks: {', '.join(marks) if marks else 'none'}; "
            f"states reached: {reached}",
            lines, states, marks,
        )
    if outcome.status == "FAIL":
        _shots, errors = scan_output(outcome.output)
        detail = (
            f"flow {path.stem} failed — {errors[0].strip()}"
            if errors
            else f"flow {path.stem} failed — "
            + (outcome.lines[0] if outcome.lines else "the run answered FAIL")
        )
        return ShotCaseResult("FAIL", detail, lines, states, marks)
    detail = outcome.lines[0] if outcome.lines else "the run did not answer"
    return ShotCaseResult("UNRUNNABLE", detail, lines, states, marks)
