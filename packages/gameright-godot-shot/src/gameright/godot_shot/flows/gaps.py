from __future__ import annotations
import re
import subprocess
from pathlib import Path
from gameright.core.found import Found, _clip, _missing_root, _rel, _root
from ..protocol import FLOW_DIR, FLOW_KEYS, ShotConfig
from .states import _check_source, _derived_cover, _prepared_sources, _publish_problems, find_states
from .listing import _covers_of, _load_declared_json, _op_counts, flow_files, load_flow
from .globs import _glob_re


def _show_at_ref(root: Path, ref: str, names: list[str]) -> dict[str, str]:
    """name -> file text at a git ref, read with ONE cat-file
    --batch process for the whole list. find_states_at_ref used
    to spawn a git show per matched file per source; across the
    archived builds the --changed gaps pass reads, that was a
    subprocess per file for what one process serves. A name the
    batch cannot serve is simply absent from the result, the way
    a failed git show skipped the file."""
    if not names:
        return {}
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "cat-file", "--batch"],
            input="".join(f"{ref}:{name}\n" for name in names).encode("utf-8"),
            capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if proc.returncode != 0:
        return {}
    out = proc.stdout
    texts: dict[str, str] = {}
    pos = 0
    for name in names:
        nl = out.find(b"\n", pos)
        if nl < 0:
            break
        header = out[pos:nl].decode("ascii", "replace")
        pos = nl + 1
        parts = header.split(" ")
        if len(parts) < 3 or parts[-1] == "missing":
            continue
        try:
            size = int(parts[-1])
        except ValueError:
            break
        blob = out[pos:pos + size]
        if len(blob) < size:
            break
        pos += size + 1  # the LF after each batch payload
        texts[name] = blob.decode("utf-8", errors="replace")
    return texts


def find_states_at_ref(root: Path, cfg: dict, ref: str,
                       prepared: list[tuple[re.Pattern, str, str]] | None = None
                       ) -> tuple[dict[str, str], bool]:
    """find_states as of a git ref, read from the object store
    (ls-tree + one cat-file --batch), never a checkout.
    ({}, False) when the ref or the repo cannot be read."""
    try:
        listed = subprocess.run(
            ["git", "-C", str(root), "ls-tree", "-r", "--name-only", ref],
            capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return {}, False
    if listed.returncode != 0:
        return {}, False
    names = listed.stdout.splitlines()
    sources = _prepared_sources(cfg) if prepared is None else prepared
    matched: list[tuple[re.Pattern, str, list[str]]] = []
    wanted: list[str] = []
    seen: set[str] = set()
    for rx, prefix, glob in sources:
        grx = _glob_re(glob)
        hits = [name for name in names if grx.match(name)]
        matched.append((rx, prefix, hits))
        for name in hits:
            if name not in seen:
                seen.add(name)
                wanted.append(name)
    texts = _show_at_ref(root, ref, wanted)
    states: dict[str, str] = {}
    for rx, prefix, hits in matched:
        for name in hits:
            text = texts.get(name)
            if text is None:
                continue
            for match in rx.finditer(text):
                states.setdefault(prefix + match.group(1), name)
    return states, True


def _states_refusal(line: str) -> Found:
    """A states.json that is present but cannot be read as
    declared: a problem, not an absence — a gaps verdict of
    found=0 over a file that is there but broken would claim
    the check examined nothing was wrong. Absence is the honest
    INFO; this is the FAIL every broken shape shares."""
    return Found(
        lines=[line],
        status="FAIL",
        fields={"found": 1, "unreadable": 1, "problems": 1},
    )


def build_gaps(root: Path, strict: bool = False, changed: str = "",
               advisory: bool = False) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the shot-gap check")
    cfg_path = root / FLOW_DIR / "states.json"
    cfg, problem, found = _load_declared_json(root, f"{FLOW_DIR}/states.json")
    if not found:
        return Found(
            lines=[
                f"No {_rel(root, cfg_path)} under this root.",
                "The gap check reads its UI-state sources from that file; "
                "a tree without shot flows has no states to check.",
            ],
            fields={"root": str(root), "found": 0},
        )
    if problem:
        return _states_refusal(problem)
    assert cfg is not None
    if "sources" not in cfg:
        # A states file with no "sources" key at all — coverage
        # data under a misspelled or renamed key — must not read
        # as the sanctioned empty list: the check would PASS
        # having examined nothing (round-19 audit F3).
        return _states_refusal(
            f"{_rel(root, cfg_path)} has no \"sources\": the gap check "
            "reads its UI-state sources from that list, so a states "
            "file without one names no sources to check. Rename the "
            "key to \"sources\" (an empty list is fine).")
    sources = cfg["sources"]
    if not isinstance(sources, list) or any(not isinstance(s, dict) for s in sources):
        return _states_refusal(
            f"{_rel(root, cfg_path)} has a bad \"sources\": it must be a list of "
            "objects, each naming a \"glob\", a \"regex\" and an optional \"prefix\".")
    problems: list[str] = []
    prepared: list[tuple[re.Pattern, str, str]] = []
    for i, src in enumerate(sources):
        src_problems, rx = _check_source(src, f"states source {i + 1}")
        problems += src_problems
        if rx is not None:
            prepared.append((rx, str(src.get("prefix", "")), str(src.get("glob", ""))))
    states = find_states(root, cfg, prepared)
    ignore = cfg.get("ignore", {}) if isinstance(cfg.get("ignore"), dict) else {}
    covered: set[str] = set()
    flow_count = 0
    for path in flow_files(root):
        data = load_flow(path)
        if data is None:
            problems.append(f"{path.stem}: unreadable JSON")
            continue
        flow_count += 1
        steps = data.get("steps", [])
        counts = _op_counts(steps)
        if counts.get("shot", 0) == 0:
            problems.append(f"{path.stem}: no shot step")
        if counts.get("assert", 0) + counts.get("assert_texts", 0) == 0:
            problems.append(f"{path.stem}: no assert (a shot of the wrong state would pass)")
        covers = _covers_of(data)
        if covers is None:
            problems.append(f"{path.stem}: \"covers\" is not a list")
            covers = []
        for entry in covers:
            if entry not in states:
                problems.append(f"{path.stem}: covers {entry} but no such state in the sources")
            covered.add(str(entry))
        covered |= _derived_cover(steps)
        by = str(data.get("covered_by") or "")
        if by and not (root / FLOW_DIR / f"{by}.json").is_file():
            problems.append(f"{path.stem}: covered_by {by} but no such flow")
        problems += _publish_problems(root, data, path.stem)
    gaps = sorted(s for s in states if s not in covered and s not in ignore)
    lines = [
        f"# shot gaps: states={len(states)} covered={len(states) - len(gaps) - sum(1 for s in states if s in ignore and s not in covered)} "
        f"ignored={len([s for s in ignore if s in states])} flows={flow_count}",
    ]
    for state in gaps:
        lines.append(f"  gap {state} (from {states[state]})")
    for problem in problems:
        lines.append(f"  problem {problem}")
    new_count = 0
    new_gaps = 0
    if changed:
        before, ok = find_states_at_ref(root, cfg, changed, prepared)
        if not ok:
            lines.append(f"  changed: {changed!r} is not a readable git ref in this tree; "
                         "the new-state check did not run.")
        else:
            fresh = sorted(s for s in states if s not in before)
            new_count = len(fresh)
            for state in fresh:
                if state in covered:
                    lines.append(f"  new {state} [covered]")
                elif state in ignore:
                    lines.append(f"  new {state} [ignored]")
                else:
                    new_gaps += 1
                    lines.append(f"  new {state} [NOT COVERED]")
            lines.append(f"  changed since {changed}: {new_count} new state(s), {new_gaps} uncovered")
    if not gaps and not problems and not new_gaps:
        lines.append("  every state has a flow, and every flow shoots and asserts.")
    if problems or new_gaps or (strict and gaps):
        status = "FAIL"
    elif gaps:
        status = "INFO"
    else:
        status = "PASS"
    if advisory and status == "FAIL":
        status = "INFO"
    return Found(
        lines=lines,
        status=status,
        fields={
            "states": len(states),
            "gaps": len(gaps),
            "problems": len(problems),
            "flows": flow_count,
            "new": new_count,
            "new_gaps": new_gaps,
            "found": 1,
        },
    )


def gaps(ctx) -> tuple[str, dict]:
    found = build_gaps(
        _root(ctx),
        strict=bool(getattr(ctx.args, "strict", False)),
        changed=str(getattr(ctx.args, "changed", "") or ""),
        advisory=bool(getattr(ctx.args, "advisory", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
