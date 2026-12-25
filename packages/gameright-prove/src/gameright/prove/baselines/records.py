from __future__ import annotations
import json
import subprocess
from pathlib import Path
from .. import baselinerecords


def _records_from_text(
    text: str, rel: str, *, dupes: bool
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict], str]:
    """({path: record}, {dupe: record}, {component: record},
    problem) — the raw records in a baseline text read from
    somewhere other than the tree (a git ref), validated in
    the grammar of the baseline's owning check: dupes=True is
    the cap grammar (size, dupe and component records),
    dupes=False the size grammar (size and component records).
    The strict loaders' rules over a text — a record outside
    the grammar is a problem in plain words, never a silent
    skip: a base that cannot be read cannot anchor a
    judgement."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {}, {}, {}, f"the size baseline at {rel} could not be read: {exc}"
    if not isinstance(data, list):
        return {}, {}, {}, (
            f"the size baseline at {rel} must be a JSON list of "
            '{"path", "bytes"} and {"component", "bytes"} records'
            if not dupes
            else f"the size baseline at {rel} must be a JSON list of "
            '{"path", "bytes"}, {"dupe", "paths"} and '
            '{"component", "bytes"} records'
        )
    sizes: dict[str, dict] = {}
    dupe_records: dict[str, dict] = {}
    components: dict[str, dict] = {}
    for index, entry in enumerate(data):
        if isinstance(entry, dict) and "component" in entry:
            if (
                not isinstance(entry.get("component"), str)
                or not entry.get("component")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return {}, {}, {}, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"component", "bytes"} record naming a component '
                    "and its banked total"
                )
            components[entry["component"]] = entry
            continue
        if not dupes:
            if (
                not isinstance(entry, dict)
                or not isinstance(entry.get("path"), str)
                or not entry.get("path")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return {}, {}, {}, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"path", "bytes"} record naming a file and its size'
                )
            sizes[entry["path"]] = entry
            continue
        if not isinstance(entry, dict):
            return {}, {}, {}, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"}, {"dupe", "paths"} or '
                '{"component", "bytes"} record'
            )
        if "path" in entry or "bytes" in entry:
            if (
                not isinstance(entry.get("path"), str)
                or not entry.get("path")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return {}, {}, {}, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"path", "bytes"} record naming a file and its size'
                )
            sizes[entry["path"]] = entry
        elif "dupe" in entry or "paths" in entry:
            paths = entry.get("paths")
            if (
                not isinstance(entry.get("dupe"), str)
                or not entry.get("dupe")
                or not isinstance(paths, list)
                or not paths
                or any(not isinstance(p, str) or not p for p in paths)
            ):
                return {}, {}, {}, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"dupe", "paths"} record naming a duplicate basename '
                    "and the paths it stands at"
                )
            dupe_records[entry["dupe"]] = entry
        else:
            return {}, {}, {}, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"}, {"dupe", "paths"} or '
                '{"component", "bytes"} record'
            )
    return sizes, dupe_records, components, ""


def _baseline_records_at_ref(
    root: Path, rel: str, ref: str, *, dupes: bool
) -> tuple[tuple[dict[str, dict], dict[str, dict], dict[str, dict]] | None, str]:
    """((size records, dupe records, component records) | None,
    problem) — the baseline's raw records as they stand at a
    git ref, for the change judgement to anchor on. None means
    no baseline stands at the ref. A ref that does not
    resolve, or git itself unrunnable, is a problem in plain
    words: an anchor that cannot be read must refuse the
    judgement, never guess at one."""
    code, _ = _git_lines(
        root, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"]
    )
    if code == -1:
        return None, (
            f"{rel}: the change base {ref!r} could not be read "
            "— git itself could not be run on this machine, so "
            "the base's baseline cannot anchor the judgement."
        )
    if code != 0:
        return None, (
            f"{rel}: the change base {ref!r} could not be read "
            "— no commit by that name in this tree's git "
            "history, so the base's baseline cannot anchor the "
            "judgement. Pass a ref that resolves (the base "
            "branch, a merge base, a commit)."
        )
    folded, fold_problem = baselinerecords.fold_baseline_at_ref(
        root, rel, ref
    )
    if fold_problem:
        return None, fold_problem
    if folded is not None:
        f_sizes, f_dupes, f_components, f_problem = _records_from_text(
            baselinerecords.payload_text(folded), rel, dupes=dupes
        )
        if f_problem:
            return None, f"at the change base {ref}: {f_problem}"
        return (f_sizes, f_dupes, f_components), ""
    code, text = _git_lines(root, ["show", f"{ref}:{rel}"])
    if code != 0:
        return None, ""
    sizes, dupe_records, components, problem = _records_from_text(
        text, rel, dupes=dupes
    )
    if problem:
        return None, f"at the change base {ref}: {problem}"
    return (sizes, dupe_records, components), ""


def _git_lines(root: Path, args: list[str]) -> tuple[int, str]:
    """(returncode, stdout) for one git read in root; (-1, "")
    when git itself cannot be run."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
        )
    except OSError:
        return -1, ""
    return result.returncode, result.stdout
