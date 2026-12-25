from __future__ import annotations
import hashlib
import json
import os
import re
from pathlib import Path
from gameright.core.found import Found, _clip, _missing_root, _rel, _root


def _derived_cover(steps: object) -> set[str]:
    cover: set[str] = set()
    if not isinstance(steps, list):
        return cover
    for step in steps:
        if not isinstance(step, dict):
            continue
        if step.get("op") == "interact" and step.get("kind"):
            cover.add("interact:" + str(step["kind"]))
        if (
            step.get("op") == "assert"
            and str(step.get("target", "")).endswith("ui.mode")
            and "equals" in step
        ):
            cover.add("ui:" + str(step["equals"]))
        cover |= _derived_cover(step.get("steps"))
    return cover


def _check_source(src: object, where: str) -> tuple[list[str], re.Pattern | None]:
    """One states.json source entry, checked the way find_states reads
    it: a "glob" pattern, a "regex" that compiles and carries a
    capture group (the state name is group 1), an optional text
    "prefix". Anything else either tracebacked the scan (an empty
    glob in pathlib, group(1) on a groupless regex) or silently
    dropped the source, leaving a green verdict that examined
    nothing — so the gaps check reports each problem and fails.

    Returns (problems, pattern): the compiled regex for a source
    that checks clean, else None. The readers validate and compile
    each source ONCE through here — the sweep found them compiling
    to check and compiling again to use, per source per call."""
    if not isinstance(src, dict):
        return [f"{where}: not an object with \"glob\" and \"regex\""], None
    problems: list[str] = []
    glob = src.get("glob")
    if not isinstance(glob, str) or not glob:
        problems.append(f"{where}: \"glob\" is {glob!r}, not a path pattern")
    regex = src.get("regex")
    rx: re.Pattern | None = None
    if not isinstance(regex, str) or not regex:
        problems.append(f"{where}: \"regex\" is {regex!r}, not a pattern")
    else:
        try:
            rx = re.compile(regex)
        except re.error as exc:
            problems.append(f"{where}: \"regex\" does not compile: {exc}")
        else:
            if rx.groups < 1:
                problems.append(
                    f"{where}: \"regex\" has no capture group — "
                    "the state name comes from group 1")
    prefix = src.get("prefix", "")
    if not isinstance(prefix, str):
        problems.append(f"{where}: \"prefix\" is {prefix!r}, not text")
    return problems, (rx if not problems else None)


def _states_source_problems(src: object, where: str) -> list[str]:
    problems, _rx = _check_source(src, where)
    return problems


def _prepared_sources(cfg: dict) -> list[tuple[re.Pattern, str, str]]:
    """(pattern, prefix, glob) per states source that checks clean,
    each validated and compiled once through _check_source."""
    prepared: list[tuple[re.Pattern, str, str]] = []
    for src in cfg.get("sources", []):
        if not isinstance(src, dict):
            continue
        problems, rx = _check_source(src, "states source")
        if problems or rx is None:
            continue
        prepared.append((rx, str(src.get("prefix", "")), str(src.get("glob", ""))))
    return prepared


def find_states(root: Path, cfg: dict,
                prepared: list[tuple[re.Pattern, str, str]] | None = None
                ) -> dict[str, str]:
    """state id -> source file, from the states.json regex sources.

    Sources that fail _states_source_problems are skipped here; the
    gaps check reports them as problems, so the skip never reads as a
    green verdict. A caller that already validated the sources (the
    gaps check) passes them as `prepared`, so the validation and
    compilation happen once for the whole check, not once per
    reader."""
    states: dict[str, str] = {}
    sources = _prepared_sources(cfg) if prepared is None else prepared
    for rx, prefix, glob in sources:
        for path in sorted(root.glob(glob)):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in rx.finditer(text):
                states.setdefault(prefix + match.group(1), _rel(root, path))
    return states


def _publish_problems(root: Path, data: dict, label: str) -> list[str]:
    """A flow's publish manifest, checked (the demo's gaps publish pass).

    Published frames live outside assets/ (they are docs of what the
    game looks like, not game art); the manifest's sha256 must match
    the file on disk, or the published picture is not what it claims.
    """
    problems: list[str] = []
    pub = data.get("publish")
    if not isinstance(pub, dict):
        return problems
    raw = str(pub.get("dir", ""))
    if not raw:
        return problems
    assets = (root / "assets").resolve()
    where = (root / raw).resolve()
    if str(where) == str(assets) or str(where).startswith(str(assets) + os.sep):
        problems.append(
            f"{label}: publish.dir {raw} is under assets/ — publish into the tree, not the asset folder")
        return problems
    man = where / (str(pub.get("prefix", "")) + "shots.json")
    if not man.is_file():
        problems.append(f"{label}: publish manifest {_rel(root, man)} is missing (run the flow's publish step)")
        return problems
    try:
        doc = json.loads(man.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        problems.append(f"{label}: publish manifest {_rel(root, man)} is not readable JSON")
        return problems
    for row in doc.get("frames", []) if isinstance(doc, dict) else []:
        name = str(row.get("file", "")) if isinstance(row, dict) else ""
        f = where / name
        if not f.is_file():
            problems.append(f"{label}: published frame {name} is missing")
        elif row.get("sha256") and hashlib.sha256(f.read_bytes()).hexdigest() != row["sha256"]:
            problems.append(f"{label}: published frame {name} changed since publish (sha mismatch)")
    return problems
