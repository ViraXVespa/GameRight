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


def change_claims(
    root: Path, rel: str, ref: str | None
) -> tuple[
    list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]] | None,
    str,
]:
    """(claims, problem) for a save run from a change's own
    tree (issue #2841): the claims standing in that change —
    the union a scoped save judges against. The versions
    are the landing reader's triple against the change's
    base ref — the merge base, HEAD, and the ref as it now
    stands, the side whose current records cover growth
    the base banked after this change forked — with the
    working copy's records folded into HEAD's side (the
    change's own standing claims, folded where decision
    records stand; the working copy is the same side's
    later statement). Where no base ref is named, the
    union is the change's own versions alone, HEAD's side
    standing as both base and incoming. (None, "")
    when no version carries any record — the save is an
    introduction, judged by the plain writer as
    introductions have always been judged; likewise when
    no git stands over the tree at all, where no change
    stands to be read. A problem means the claims cannot
    be read and the save must refuse rather than fall back
    to the whole-tree form: git unrunnable, or a version
    unresolvable in a tree where a baseline stands to be
    judged.

    The whole-tree save — every grown entry in the tree
    minted under the running change's pair — stands only
    where the weekly consolidation act's charter invokes
    it (the baselines report's save, in that act's course);
    a save from a change's tree is not that invocation,
    and this reader is what stands in its place."""
    from .baseline import _prior_baseline_entries

    def merge_side(head_version, working):
        """The change's own side of the union: HEAD's records
        with the working copy's records folded in, entry by
        entry — the working copy is the same side's later
        statement, so its record wins where it records at
        least as much, and HEAD's stands where the working
        copy recorded less. The union keeps the landing
        reader's three-version shape: base, this side, the
        base ref."""
        merged = []
        for kind_idx in range(3):
            out = dict(head_version[kind_idx])
            for name, record in working[kind_idx].items():
                current = out.get(name)
                if current is None:
                    out[name] = record
                    continue

                def weight(rec: dict) -> int:
                    if kind_idx == 1:
                        paths = rec.get("paths")
                        return len(paths) if isinstance(paths, list) else -1
                    size = _recorded_size(rec)
                    return size if size is not None else -1

                if weight(record) >= weight(current):
                    out[name] = record
            merged.append(out)
        return tuple(merged)

    def refuse(why: str) -> tuple[None, str]:
        return None, (
            f"{rel}: the scoped save could not read the "
            f"claims standing in this change — {why}. The "
            "whole-tree save stands only in the weekly "
            "consolidation act's course; nothing was "
            "written."
        )

    working = _prior_baseline_entries(root, rel)
    code, _ = _git_lines(root, ["rev-parse", "--git-dir"])
    if code != 0 and code != -1:
        # No git stands over this tree at all: no change
        # stands in it and no other course's claims stand
        # to be read — the plain writer judges the save,
        # as it judges an introduction.
        return None, ""
    if code == -1:
        if any(working):
            return refuse(
                "git itself could not be run on this machine, "
                "so the change's committed claims cannot be read"
            )
        return None, ""
    if ref is not None:
        claims3, problem = landing_claims(root, rel, ref)
        if problem:
            code_h, _ = _git_lines(
                root, ["rev-parse", "--verify", "--quiet", "HEAD^{commit}"]
            )
            committed = (
                _baseline_records_at(root, "HEAD", rel)
                if code_h == 0
                else ({}, {}, {})
            )
            if any(working) or any(committed):
                return refuse(
                    f"the change's versions against {ref!r} "
                    "did not resolve"
                )
            return None, ""
        claims = [
            claims3[0],
            merge_side(claims3[1], working),
            claims3[2],
        ]
        if not any(any(version) for version in claims):
            return None, ""
        return claims, ""
    code, _ = _git_lines(
        root, ["rev-parse", "--verify", "--quiet", "HEAD^{commit}"]
    )
    if code != 0:
        if any(working):
            return refuse(
                "HEAD does not resolve to a commit, so the "
                "change's committed claims cannot be read"
            )
        return None, ""
    committed = _baseline_records_at(root, "HEAD", rel)
    if not any(working) and not any(committed):
        return None, ""
    return [committed, merge_side(committed, working), committed], ""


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
