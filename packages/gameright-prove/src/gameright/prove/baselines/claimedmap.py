from __future__ import annotations
from pathlib import Path
from .raises import _ISSUE_REF
from .claimed import _claimed_entry_problems
from .base import _entry_base_problems
from .records import _git_lines
from .baselineform import _recorded_size


def _merge_base_ref(root: Path, ref: str) -> str | None:
    """The merge base of HEAD and ref in root's git, as a
    commit sha — None where git cannot be run or the two
    share no ancestor. The change judgement's scoping anchor
    (issue #1243): what stood where the change diverged."""
    code, out = _git_lines(root, ["merge-base", "HEAD", ref])
    if code != 0:
        return None
    lines = out.strip().splitlines()
    sha = lines[0].strip() if lines else ""
    return sha or None


def _claimed_size_map(
    rel: str,
    ref: str,
    base_records: dict[str, dict],
    claim_records: dict[str, dict],
    anchor_records: dict[str, dict] | None = None,
    *,
    rise_covered=None,
    chain_records: dict[str, dict] | None = None,
) -> tuple[dict[str, int], list[str]]:
    """({name: bytes}, problems) — the base's recorded sizes
    for one record kind (files, or the component tier's
    totals), with each upward claim applied where its raise
    records cover the move. The coverage rule is the base
    check's per-entry one (_entry_base_problems): records
    chaining from the base value to the claimed value, the
    history append-only. A claim the records do not cover
    stands as the pawl's problems and raises nothing.

    With anchor_records standing (the baseline's records at
    the change's merge base, issue #1243), the scoped rule
    (_claimed_entry_problems) judges instead: the claim is
    taxed for its own moves, not for the base's declared
    movement after the merge base. chain_records, where
    they stand, are the tree's standing history for this
    kind — every record that states an entry, its chained
    records and its standing claims alike, gathered as
    one raises list per entry: the scoped rule reads them
    beside the claim, so a record a banking landing wrote
    after the claim was written does not read as the
    claim's removal (issue #2840).

    rise_covered, when given, is the component tier's
    claims-coverage predicate (issue #2026) —
    (name, base value, claimed value) -> bool, judged by
    the caller against the standing claims' own records
    (_component_rise_covered). An upward claim it covers
    is excused the pair: the entry judges apply it and
    raise the claim. Only the component tier's call passes
    one; size entries are judged by the chain alone, as
    before."""
    effective: dict[str, int] = {}
    for name, record in base_records.items():
        size = _recorded_size(record)
        if size is not None:
            effective[name] = size
    problems: list[str] = []
    for name in sorted(claim_records):
        claim = _recorded_size(claim_records[name])
        if claim is None:
            continue
        base_size = effective.get(name)
        if base_size is not None and claim <= base_size:
            continue
        excused = bool(
            rise_covered is not None
            and rise_covered(name, base_size, claim)
        )
        if anchor_records is None:
            entry_problems = _entry_base_problems(
                rel,
                ref,
                name,
                base_size,
                claim,
                base_records.get(name) or {},
                claim_records[name],
                rise_covered=excused,
            )
        else:
            anchor_record = anchor_records.get(name) or {}
            entry_problems = _claimed_entry_problems(
                rel,
                ref,
                name,
                base_size,
                claim,
                base_records.get(name) or {},
                claim_records[name],
                _recorded_size(anchor_record),
                anchor_record,
                rise_covered=excused,
                chain_record=(chain_records or {}).get(name),
            )
        if entry_problems:
            problems += entry_problems
        else:
            effective[name] = claim
    return effective, problems


def _dupe_raise_record_problem(record) -> str:
    """Why a raise record on a dupe entry cannot stand, or ""
    — the size record's validation (_size_raise_record_problem)
    for path lists: from is a list of paths or null (a new
    entry), to is a list of paths, the reason is stated, the
    issue is named in the form #1234."""
    if not isinstance(record, dict):
        return "it is not a record object"
    frm, to = record.get("from"), record.get("to")

    def _paths(value) -> bool:
        return (
            isinstance(value, list)
            and bool(value)
            and all(isinstance(p, str) and p for p in value)
        )

    if not (frm is None or _paths(frm)):
        return "its from is neither a list of paths nor null (a new entry)"
    if not _paths(to):
        return "its to is not a list of paths"
    if not isinstance(record.get("reason"), str) or not record["reason"].strip():
        return "it states no reason"
    if not isinstance(record.get("issue"), str) or not _ISSUE_REF.match(
        record["issue"]
    ):
        return "it names no authorising issue (in the form #1234)"
    return ""
