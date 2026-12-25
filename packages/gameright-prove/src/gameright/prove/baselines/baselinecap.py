from __future__ import annotations
import json
from pathlib import Path
from .baseline import _standing_payload


def _load_cap_baseline(
    root: Path, rel: str
) -> tuple[
    dict[str, int] | None,
    dict[str, list[str]] | None,
    dict[str, int] | None,
    str,
]:
    """({path: bytes} | None, {basename: [paths]} | None,
    {component: bytes} | None, problem).

    None maps mean no baseline file stands at rel — the ratchet
    simply does not engage. A file that stands but cannot be
    read as a list of {"path", "bytes"}, {"dupe", "paths"} and
    {"component", "bytes"} records (the component tier's banked
    totals, issue #748) is a problem in plain words, on the
    size loader's reasoning: a broken baseline must never
    silently read as no baseline."""
    folded, fold_problem = _standing_payload(root, rel)
    if fold_problem:
        return None, None, None, fold_problem
    if folded is not None:
        data = folded
    else:
        path = root / rel
        if not path.is_file():
            return None, None, None, ""
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            return None, None, None, (
                f"the size baseline at {rel} could not be read: {exc}"
            )
        if not isinstance(data, list):
            return None, None, None, (
                f"the size baseline at {rel} must be a JSON list of "
                '{"path", "bytes"}, {"dupe", "paths"} and '
                '{"component", "bytes"} records'
            )
    sizes: dict[str, int] = {}
    dupes: dict[str, list[str]] = {}
    components: dict[str, int] = {}
    for index, entry in enumerate(data):
        if not isinstance(entry, dict):
            return None, None, None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"}, {"dupe", "paths"} or '
                '{"component", "bytes"} record'
            )
        if "component" in entry:
            if (
                not isinstance(entry.get("component"), str)
                or not entry.get("component")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return None, None, None, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"component", "bytes"} record naming a component '
                    "and its banked total"
                )
            components[entry["component"]] = entry["bytes"]
        elif "path" in entry or "bytes" in entry:
            if (
                not isinstance(entry.get("path"), str)
                or not entry.get("path")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return None, None, None, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"path", "bytes"} record naming a file and its size'
                )
            sizes[entry["path"]] = entry["bytes"]
        elif "dupe" in entry or "paths" in entry:
            paths = entry.get("paths")
            if (
                not isinstance(entry.get("dupe"), str)
                or not entry.get("dupe")
                or not isinstance(paths, list)
                or not paths
                or any(not isinstance(p, str) or not p for p in paths)
            ):
                return None, None, None, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"dupe", "paths"} record naming a duplicate basename '
                    "and the paths it stands at"
                )
            dupes[entry["dupe"]] = sorted(paths)
        else:
            return None, None, None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"}, {"dupe", "paths"} or '
                '{"component", "bytes"} record'
            )
    return sizes, dupes, components, ""


def _recorded_paths(record: dict) -> list[str] | None:
    """The judged paths a standing dupe record carries, or
    None when its "paths" cannot be read as a non-empty list
    of names — the size half's unreadable rule, for dupes."""
    paths = record.get("paths")
    if (
        isinstance(paths, list)
        and paths
        and all(isinstance(p, str) and p for p in paths)
    ):
        return sorted(paths)
    return None


def _dupe_raise_moves(
    prior_dupes: dict[str, dict], dupes: dict[str, list[str]]
) -> list[tuple[str, list[str] | None, list[str]]]:
    """[(basename, from, to)] — the upward moves a re-save
    would make in the dupe half: every dupe the baseline never
    recorded, and every recorded dupe standing at paths beyond
    its recorded set (the _dupe_split "grown" shape)."""
    moves: list[tuple[str, list[str] | None, list[str]]] = []
    for base in sorted(dupes):
        record = prior_dupes.get(base)
        if record is None:
            moves.append((base, None, sorted(dupes[base])))
            continue
        before = _recorded_paths(record)
        if before is not None and set(dupes[base]) - set(before):
            moves.append((base, before, sorted(dupes[base])))
    return moves
