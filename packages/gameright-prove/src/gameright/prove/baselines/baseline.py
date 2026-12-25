from __future__ import annotations
import json
import re
from pathlib import Path
from .. import baselinerecords
from ..trackedfiles import drop_uncarried


FILE_CAP_BASELINE = "design/file-cap-baseline.json"


DOCS_BASELINE = "design/docs-baseline.json"


SCRIPT_CAP_BASELINE = "design/script-cap-baseline.json"


def _standing_payload(root: Path, rel: str) -> tuple[list | None, str]:
    """(payload, problem) for a baseline whose decision
    records stand in the tree (issue #1747): the records'
    fold is the baseline, and a materialized JSON file —
    when one stands at all — is only its copy. A None
    payload with no problem means no records stand and the
    file form governs, exactly as before."""
    if not baselinerecords.records_stand(root, rel):
        return None, ""
    payload, _heads, problem = baselinerecords.fold_baseline(root, rel)
    if payload is not None and not problem:
        payload = drop_uncarried(root, payload)
    return payload, problem


def _records_from_payload(
    data: list,
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """({path: record}, {dupe: record}, {component: record})
    from a parsed baseline payload — the lenient keying
    _prior_records_from_text applies to a text, for callers
    holding the payload itself (a records fold)."""
    sizes: dict[str, dict] = {}
    dupes: dict[str, dict] = {}
    components: dict[str, dict] = {}
    for entry in data:
        if not isinstance(entry, dict):
            continue
        name = entry.get("path")
        if isinstance(name, str) and name:
            sizes[name] = entry
            continue
        name = entry.get("dupe")
        if isinstance(name, str) and name:
            dupes[name] = entry
            continue
        name = entry.get("component")
        if isinstance(name, str) and name:
            components[name] = entry
    return sizes, dupes, components


def _load_size_baseline(
    root: Path, rel: str
) -> tuple[dict[str, int] | None, dict[str, int] | None, str]:
    """({path: bytes} | None, {component: bytes} | None, problem)
    for a size baseline file.

    None maps mean no baseline file stands at rel — the
    ratchet simply does not engage. A file that stands but cannot
    be read as a list of {"path", "bytes"} records (and, since
    issue #748, {"component", "bytes"} records — a declared
    component's banked total, judged by the same split) is a
    problem in plain words: a broken baseline must never
    silently read as no baseline, or the ratchet would acquit
    nothing and the failure would look like new debt everywhere."""
    folded, fold_problem = _standing_payload(root, rel)
    if fold_problem:
        return None, None, fold_problem
    if folded is not None:
        data = folded
    else:
        path = root / rel
        if not path.is_file():
            return None, None, ""
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            return None, None, f"the size baseline at {rel} could not be read: {exc}"
        if not isinstance(data, list):
            return None, None, (
                f"the size baseline at {rel} must be a JSON list of "
                '{"path", "bytes"} and {"component", "bytes"} records'
            )
    entries: dict[str, int] = {}
    components: dict[str, int] = {}
    for index, entry in enumerate(data):
        if isinstance(entry, dict) and "component" in entry:
            if (
                not isinstance(entry.get("component"), str)
                or not entry.get("component")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return None, None, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"component", "bytes"} record naming a component '
                    "and its banked total"
                )
            components[entry["component"]] = entry["bytes"]
            continue
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("path"), str)
            or not entry.get("path")
            or not isinstance(entry.get("bytes"), int)
            or isinstance(entry.get("bytes"), bool)
        ):
            return None, None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"} record naming a file and its size'
            )
        entries[entry["path"]] = entry["bytes"]
    return entries, components, ""


def _prior_records_from_text(
    text: str,
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """({path: record}, {dupe: record}, {component: record}) —
    the raw records in one baseline text, keyed as
    _prior_baseline_entries keys them.

    The lenient parse both readers share: a text that cannot be
    read as a list of records carries nothing forward."""
    try:
        data = json.loads(text)
    except ValueError:
        return {}, {}, {}
    if not isinstance(data, list):
        return {}, {}, {}
    sizes: dict[str, dict] = {}
    dupes: dict[str, dict] = {}
    components: dict[str, dict] = {}
    for entry in data:
        if not isinstance(entry, dict):
            continue
        name = entry.get("path")
        if isinstance(name, str) and name:
            sizes[name] = entry
            continue
        name = entry.get("dupe")
        if isinstance(name, str) and name:
            dupes[name] = entry
            continue
        name = entry.get("component")
        if isinstance(name, str) and name:
            components[name] = entry
    return sizes, dupes, components


def _prior_baseline_entries(
    root: Path, rel: str
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """({path: record}, {dupe: record}, {component: record}) —
    the raw records standing at rel, for a re-save to carry
    forward (issue #463).

    Lenient where the loaders are strict: a file that stands but
    cannot be read as a list of records carries nothing forward,
    because a re-save is also the remedy for a broken baseline
    and must never refuse to write. Records are keyed by their
    "path" / "dupe" / "component" when it names one; a later
    record for the same name stands over an earlier one, as in
    the loaders."""
    folded, fold_problem = _standing_payload(root, rel)
    if folded is not None:
        return _records_from_payload(folded)
    if fold_problem:
        return {}, {}, {}
    path = root / rel
    if not path.is_file():
        return {}, {}, {}
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return {}, {}, {}
    return _prior_records_from_text(text)


_FORM_HEAD = re.compile(r"\s*\[\s*")


_FORM_TAIL = re.compile(r"\s*\]\s*")


_FORM_GAP = re.compile(r",\s*")
