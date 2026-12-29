from __future__ import annotations
import json
from pathlib import Path
from .baseline import DOCS_BASELINE, FILE_CAP_BASELINE, SCRIPT_CAP_BASELINE
from .component import RAISES_KEY, _component_refusal_lines, _raise_record, _tracked_sizes
from .raises import _allowance_problem, _raise_refusal_lines
from .componentcovered import _claims_component_totals, _component_rise_covered, _landing_dupe_moves
from .landingcarry import _claims_from_payload, _greatest_claim_records, _landing_carry, _landing_idempotence_defect
from .landing import _landing_component_moves, _landing_size_moves
from .baselineform import _store_baseline


def _landing_cap_payload(
    rel: str,
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    over: dict[str, int],
    dupes: dict[str, list[str]],
    allowance: tuple[str, str] | None = None,
    *,
    components: dict[str, int] | None = None,
    measured: dict[str, int] | None = None,
    component_members: dict[str, list[str]] | None = None,
    verify: bool = True,
) -> tuple[list | None, list[str], list[str]]:
    """(payload, refusal lines, defect lines) — the cap
    writer's landing derivation, computed without writing:
    the size half as in _landing_size_payload, the dupe half
    judged against the union of the paths any version
    recorded, the component tier's records derived from the
    totals the save owns (or the claims' own totals, carried
    forward), the whole verified idempotent the same way
    before anything is written. The size half's derived
    entries are the tracked universe against the claims
    (issue #924), as in _landing_size_payload."""
    totals = (
        components
        if components is not None
        else _claims_component_totals(claims)
    )
    banked = _tracked_sizes(
        _greatest_claim_records(claims),
        over,
        over if measured is None else measured,
    )
    size_moves = _landing_size_moves(claims, banked)
    dupe_moves = _landing_dupe_moves(claims, dupes)
    component_moves = _landing_component_moves(claims, totals)
    covered = {
        name
        for name, frm, to in component_moves
        if allowance is None
        and frm is not None
        and _component_rise_covered(
            claims, name, frm, to, measured,
            (component_members or {}).get(name),
        )
    }
    uncovered = [
        move for move in component_moves if move[0] not in covered
    ]
    if size_moves or dupe_moves or uncovered:
        if allowance is None:
            return None, _raise_refusal_lines(
                rel, size_moves, dupe_moves
            ) + _component_refusal_lines(rel, uncovered), []
        problem = _allowance_problem(allowance)
        if problem:
            return None, [problem], []
    moved_sizes = {path: (frm, to) for path, frm, to in size_moves}
    moved_dupes = {base: (frm, to) for base, frm, to in dupe_moves}
    moved_components = {
        name: (frm, to)
        for name, frm, to in component_moves
        if allowance is not None or name not in covered
    }
    payload = []
    for path in sorted(banked):
        extras, raises, carry_problem = _landing_carry(claims, "path", path, rel)
        if carry_problem:
            return None, [], [carry_problem]
        record: dict = {"path": path, "bytes": banked[path]}
        record.update(extras)
        if path in moved_sizes:
            frm, to = moved_sizes[path]
            raises = [*raises, _raise_record(frm, to, allowance)]
        if raises:
            record[RAISES_KEY] = raises
        payload.append(record)
    for base in sorted(dupes):
        extras, raises, carry_problem = _landing_carry(claims, "dupe", base, rel)
        if carry_problem:
            return None, [], [carry_problem]
        record = {"dupe": base, "paths": sorted(dupes[base])}
        record.update(extras)
        if base in moved_dupes:
            frm, to = moved_dupes[base]
            raises = [*raises, _raise_record(frm, to, allowance)]
        if raises:
            record[RAISES_KEY] = raises
        payload.append(record)
    for name in sorted(totals):
        extras, raises, carry_problem = _landing_carry(claims, "component", name, rel)
        if carry_problem:
            return None, [], [carry_problem]
        record = {"component": name, "bytes": totals[name]}
        record.update(extras)
        if name in moved_components:
            frm, to = moved_components[name]
            raises = [*raises, _raise_record(frm, to, allowance)]
        if raises:
            record[RAISES_KEY] = raises
        payload.append(record)
    if verify:
        second, refused, defect = _landing_cap_payload(
            rel,
            _claims_from_payload(payload),
            over,
            dupes,
            components=components,
            measured=measured,
            component_members=component_members,
            verify=False,
        )
        if refused or defect or second is None:
            return None, [], [
                f"{rel}: the landing derivation could not be "
                "verified idempotent — deriving its payload "
                "again, against the payload standing as its "
                "claims, refused where the first derivation "
                "wrote. Nothing was written. This is a defect "
                "in the derivation, not in the tree."
            ]
        defect = _landing_idempotence_defect(rel, payload, second)
        if defect:
            return None, [], defect
    return payload, [], []


def _write_cap_baseline_at_landing(
    root: Path,
    rel: str,
    over: dict[str, int],
    dupes: dict[str, list[str]],
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    allowance: tuple[str, str] | None = None,
    *,
    components: dict[str, int] | None = None,
    measured: dict[str, int] | None = None,
    component_members: dict[str, list[str]] | None = None,
) -> tuple[list[str], list[str]]:
    """Write the merged tree's measured over map and dupe
    map as the baseline at rel, derived at landing:
    (refusal lines, defect lines) — both empty means the
    file was written, the derivation verified idempotent
    before it wrote."""
    payload, refusal, defect = _landing_cap_payload(
        rel, claims, over, dupes, allowance, components=components,
        measured=measured, component_members=component_members,
    )
    if payload is None:
        return refusal, defect
    try:
        _store_baseline(root, rel, payload, landing=True)
    except ValueError as exc:
        # As in the plain writers: the store's refusal is
        # this save's stated refusal, in its own words
        # (issue #1874).
        return [str(exc)], []
    return [], []


GROWTH_LEDGER = "design/baseline-growth.json"


LEDGER_BASELINES = (FILE_CAP_BASELINE, DOCS_BASELINE, SCRIPT_CAP_BASELINE)


def _parse_ledger_text(
    text: str | None,
) -> tuple[list[dict] | None, str]:
    """(records | None, problem) for ledger text read from a
    tree or a git ref: None records means the ledger does
    not stand there — no records yet, a state, not a
    failure. A file that stands but cannot be read as a
    JSON list of record objects is a problem in plain
    words: a broken ledger must never silently read as no
    ledger."""
    if text is None:
        return None, ""
    try:
        data = json.loads(text)
    except ValueError as exc:
        return None, f"{GROWTH_LEDGER} cannot be read as JSON: {exc}"
    if not isinstance(data, list) or any(
        not isinstance(record, dict) for record in data
    ):
        return None, (
            f"{GROWTH_LEDGER} must be a JSON list of record objects"
        )
    return data, ""
