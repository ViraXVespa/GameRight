from __future__ import annotations
import json
from pathlib import Path
from ..doclayout import tree_path
from .configkeys import STATE_REL, _parse_ts


# ---------------------------------------------------------------------------
# the watermark state — the tool's only state, kept apart from output.
# ---------------------------------------------------------------------------


def _load_state_file(root: Path) -> tuple[dict | None, str]:
    """(state mapping, problem) for the state file, the one read
    the watermark and roadmap-memory loads share, so the two can
    never disagree about the file's shape.

    A missing file is an empty state. A present file that cannot
    be read or is not the state's shape is a problem, never a
    silent reset — resetting would quietly widen every window the
    state exists to bound."""
    path = tree_path(root, STATE_REL)
    if not path.exists():
        return {}, ""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None, (
            f"{STATE_REL} cannot be read as the watermark state "
            "(JSON mapping requesters to repos to instants). Nothing "
            "was written; fix or remove the file to start over."
        )
    if not isinstance(data, dict) or not isinstance(data.get("watermarks", {}), dict):
        return None, (
            f"{STATE_REL} is not the watermark state's shape "
            "({'watermarks': {requester: {repo: instant}}}). Nothing "
            "was written; fix or remove the file to start over."
        )
    return data, ""


def load_state(
    root: Path,
) -> tuple[
    dict[str, dict[str, str]],
    dict[str, dict[str, dict[str, int]]],
    str,
]:
    """(watermarks, roadmap memory, problem) for the state file.

    The watermarks map {requester: {repo: iso instant}}. The
    roadmap memory maps {requester: {repo: {done, total,
    percent}}}: the roadmap figures the requester's last
    successful run read for each repo — the baseline the report's
    Roadmap Progress delta measures from (issue #475). A state
    written before the memory existed (version 1, no ``roadmaps``
    key) reads as an empty memory: the figures were never
    recorded, and the report says so rather than inventing a
    baseline."""
    data, problem = _load_state_file(root)
    if data is None:
        return {}, {}, problem
    marks: dict[str, dict[str, str]] = {}
    for requester, per_repo in data.get("watermarks", {}).items():
        if not isinstance(per_repo, dict):
            continue
        marks[str(requester)] = {
            str(repo): str(instant)
            for repo, instant in per_repo.items()
            if isinstance(instant, str) and _parse_ts(instant) is not None
        }
    memory: dict[str, dict[str, dict[str, int]]] = {}
    raw_memory = data.get("roadmaps", {})
    if isinstance(raw_memory, dict):
        for requester, per_repo in raw_memory.items():
            if not isinstance(per_repo, dict):
                continue
            entry: dict[str, dict[str, int]] = {}
            for repo, figures in per_repo.items():
                if isinstance(figures, dict) and all(
                    isinstance(figures.get(key), int)
                    for key in ("done", "total", "percent")
                ):
                    entry[str(repo)] = {
                        key: figures[key]
                        for key in ("done", "total", "percent")
                    }
            memory[str(requester)] = entry
    return marks, memory, ""


def load_watermarks(root: Path) -> tuple[dict[str, dict[str, str]], str]:
    """(watermarks, problem): {requester: {repo: iso instant}} —
    the watermark half of :func:`load_state`, kept for the callers
    that track windows only."""
    marks, _memory, problem = load_state(root)
    return marks, problem


def _stamp_ok(stamp: object) -> bool:
    """Whether one stored run stamp carries every field the
    reuse path stands on, in the shape that path reads. A stamp
    that fails this is no stamp: the run reads in full rather
    than reusing a record it cannot stand behind."""
    if not isinstance(stamp, dict):
        return False
    if _parse_ts(stamp.get("run_at")) is None:
        return False
    if not isinstance(stamp.get("head"), dict):
        return False
    citations = stamp.get("citations")
    if not isinstance(citations, dict) or not all(
        isinstance(number, str)
        and (state is None or isinstance(state, str))
        for number, state in citations.items()
    ):
        return False
    items = stamp.get("items")
    if not isinstance(items, dict) or not all(
        isinstance(item_id, str) and isinstance(status, str)
        for item_id, status in items.items()
    ):
        return False
    derivation = stamp.get("derivation")
    if derivation is not None and not isinstance(derivation, dict):
        return False
    issue_states = stamp.get("issue_states")
    if not isinstance(issue_states, dict) or not all(
        isinstance(number, str) and isinstance(state, str)
        for number, state in issue_states.items()
    ):
        return False
    if not isinstance(stamp.get("open_total"), int):
        return False
    section = stamp.get("section")
    if not isinstance(section, dict) or not isinstance(
        section.get("roadmap"), dict
    ):
        return False
    return True


def load_stamps(root: Path) -> dict[str, dict[str, dict]]:
    """The run stamps: {requester: {repo: stamp}} (issue #875).

    A state written before stamps existed (version 2 and
    earlier, no ``stamps`` key) reads as carrying none. Each
    entry is shape-checked on the way in (:func:`_stamp_ok`):
    a malformed stamp is dropped, never reused and never a
    refusal — the run it would have served simply reads in
    full, exactly as a run with no stamp does."""
    data, _problem = _load_state_file(root)
    stamps: dict[str, dict[str, dict]] = {}
    if not isinstance(data, dict):
        return stamps
    raw = data.get("stamps", {})
    if not isinstance(raw, dict):
        return stamps
    for requester, per_repo in raw.items():
        if not isinstance(per_repo, dict):
            continue
        entry = {
            str(repo): stamp
            for repo, stamp in per_repo.items()
            if _stamp_ok(stamp)
        }
        if entry:
            stamps[str(requester)] = entry
    return stamps


def save_state(
    root: Path,
    marks: dict[str, dict[str, str]],
    memory: dict[str, dict[str, dict[str, int]]],
    stamps: dict[str, dict[str, dict]] | None = None,
) -> None:
    """Write the whole state — watermarks, roadmap memory and
    run stamps in one file, one write, so a run can never
    advance a window without recording what it read beside it.
    State version 3: version 1 carried the watermarks alone,
    version 2 added the roadmap memory, and version 3 the run
    stamps (issue #875); the loads still read every earlier
    version. A caller that passes no stamps preserves the ones
    already on disk, exactly as it preserves the memory."""
    if stamps is None:
        data, _problem = _load_state_file(root)
        raw = data.get("stamps", {}) if isinstance(data, dict) else {}
        stamps = raw if isinstance(raw, dict) else {}
    path = tree_path(root, STATE_REL)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = (
        json.dumps(
            {
                "version": 3,
                "watermarks": marks,
                "roadmaps": memory,
                "stamps": stamps,
            },
            indent=2,
        )
        + "\n"
    )
    path.write_text(body, encoding="utf-8")


def save_watermarks(root: Path, marks: dict[str, dict[str, str]]) -> None:
    """Save the watermarks, preserving the roadmap memory and
    the run stamps already on disk — the old call shape over
    :func:`save_state`."""
    _marks, memory, _problem = load_state(root)
    save_state(root, marks, memory)
