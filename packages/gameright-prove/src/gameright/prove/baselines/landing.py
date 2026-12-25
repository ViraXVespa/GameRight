from __future__ import annotations
from pathlib import Path
from .. import baselinerecords
from .records import _git_lines
from .baseline import _prior_records_from_text, _records_from_payload
from .baselineform import _recorded_size


def _baseline_records_at(
    root: Path, ref: str, rel: str
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """The raw baseline records standing at one git ref — no
    records when the file does not stand at the ref. Where
    decision records stand at the ref (issue #1747), the
    fold at the ref is the baseline there."""
    folded, fold_problem = baselinerecords.fold_baseline_at_ref(
        root, rel, ref
    )
    if folded is not None and not fold_problem:
        return _records_from_payload(folded)
    code, text = _git_lines(root, ["show", f"{ref}:{rel}"])
    if code != 0:
        return {}, {}, {}
    return _prior_records_from_text(text)


def landing_claims(
    root: Path, rel: str, ref: str
) -> tuple[
    list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]] | None,
    str,
]:
    """(claims, problem) for a landing derivation of the
    baseline at rel against the incoming ref: claims is the
    three (size records, dupe records, component records)
    triples a merge is made of, in base / ours / theirs
    order — the baseline at the merge base of HEAD and ref,
    at HEAD, and at ref. A version where the baseline does
    not stand contributes no records. A problem means the
    derivation cannot read its claims and must refuse rather
    than guess: git unrunnable, the ref or HEAD unresolvable,
    or no merge base standing between them (two histories
    that share no ancestor have no claims in common to derive
    from)."""
    code, _ = _git_lines(
        root, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"]
    )
    if code == -1:
        return None, (
            f"{rel}: the landing derivation could not read its "
            "claims — git itself could not be run on this "
            "machine, so neither side's recorded baseline can "
            "be read. Nothing was written."
        )
    if code != 0:
        return None, (
            f"{rel}: the landing derivation could not read its "
            f"claims — the incoming ref {ref!r} does not "
            "resolve to a commit in this tree's git history, "
            "so the landed side's recorded baseline cannot be "
            "read. Name the ref the merge lands with (a "
            "branch, origin/main, MERGE_HEAD while a merge "
            "stands uncommitted). Nothing was written."
        )
    code, _ = _git_lines(
        root, ["rev-parse", "--verify", "--quiet", "HEAD^{commit}"]
    )
    if code != 0:
        return None, (
            f"{rel}: the landing derivation could not read its "
            "claims — HEAD does not resolve to a commit, so "
            "this branch's recorded baseline cannot be read. "
            "Nothing was written."
        )
    code, base = _git_lines(root, ["merge-base", "HEAD", ref])
    base = base.strip()
    if code != 0 or not base:
        return None, (
            f"{rel}: the landing derivation could not read its "
            f"claims — HEAD and {ref!r} share no merge base, "
            "so the two sides' baselines have no common "
            "ancestor to derive from. Nothing was written."
        )
    claims = [
        _baseline_records_at(root, base, rel),
        _baseline_records_at(root, "HEAD", rel),
        _baseline_records_at(root, ref, rel),
    ]
    return claims, ""


def _landing_size_moves(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    over: dict[str, int],
) -> list[tuple[str, int | None, int]]:
    """[(path, from, to)] — the upward moves a landing
    derivation would make against the union of the claims:
    every measured entry no version recorded (from is None)
    and every entry measured above the greatest size any
    version recorded for it (from is that size). An entry a
    version recorded with an unreadable size is not judged a
    move, as in _size_raise_moves: the derivation repairs
    the record, and repairing is not pardoning."""
    moves: list[tuple[str, int | None, int]] = []
    for path in sorted(over):
        records = [
            sizes[path] for sizes, _dupes, _comps in claims if path in sizes
        ]
        if not records:
            moves.append((path, None, over[path]))
            continue
        recorded = [_recorded_size(record) for record in records]
        if any(size is None for size in recorded):
            continue
        claimed = max(size for size in recorded if size is not None)
        if over[path] > claimed:
            moves.append((path, claimed, over[path]))
    return moves


def _landing_component_moves(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    totals: dict[str, int],
) -> list[tuple[str, int | None, int]]:
    """[(name, from, to)] — the component tier's landing
    moves (issue #748): the size moves' shape over the
    claims' component records — every measured total no
    version recorded, and every total measured above the
    greatest total any version recorded for it."""
    moves: list[tuple[str, int | None, int]] = []
    for name in sorted(totals):
        records = [
            comps[name] for _sizes, _dupes, comps in claims if name in comps
        ]
        if not records:
            moves.append((name, None, totals[name]))
            continue
        recorded = [_recorded_size(record) for record in records]
        if any(size is None for size in recorded):
            continue
        claimed = max(size for size in recorded if size is not None)
        if totals[name] > claimed:
            moves.append((name, claimed, totals[name]))
    return moves
