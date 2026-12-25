from __future__ import annotations
import json
from .raises import _ISSUE_REF
from .lines import _debt_closing_lines


def _dupe_baseline_lines(
    check: str,
    rel: str,
    recorded: dict[str, list[str]],
    standing: dict[str, list[str]],
    new: dict[str, list[str]],
    grown: dict[str, list[str]],
    stale: dict[str, list[str]],
    current: dict[str, list[str]],
) -> list[str]:
    """The ratchet's report lines for the dupe half of a cap
    baseline, mirroring the size half's rows."""
    lines = [
        f"baseline dupes: {rel} records {len(recorded)} duplicate "
        f"basename(s); {len(standing)} stand as recorded"
    ]
    for base, paths in sorted(new.items()):
        lines.append(
            f"DUPE-NEW\t{base}\t" + " | ".join(paths)
            + " — duplicate basename not in the baseline"
        )
    for base, paths in sorted(grown.items()):
        lines.append(
            f"DUPE-GREW\t{base}\t" + " | ".join(paths)
            + f" — the baseline records {' | '.join(recorded[base])}; "
            "more paths than recorded is new debt"
        )
    for base, seen in sorted(stale.items()):
        now = current.get(base)
        now_desc = " | ".join(now) if now else "resolved or gone"
        lines.append(
            f"DUPE-STALE\t{base}\t— the baseline records "
            f"{' | '.join(seen)}, the dupe now stands at {now_desc}"
        )
    lines += _debt_closing_lines(
        growth=bool(new or grown), shrink=bool(stale)
    )
    return lines


def _component_baseline_fields(
    fields: dict,
    standing: dict,
    new: dict,
    grown: dict,
    stale: dict,
) -> dict:
    """The component tier's baseline fields: the standing
    totals counted, the new and grown counted together as
    unbaselined, the stale records counted — the dupe half's
    field shape, for totals."""
    return {
        **fields,
        "components_baselined": len(standing),
        "components_unbaselined": len(new) + len(grown),
        "components_stale": len(stale),
    }


def _component_baseline_lines(
    check: str,
    rel: str,
    recorded: dict[str, int],
    standing: dict[str, int],
    new: dict[str, int],
    grown: dict[str, int],
    stale: dict[str, int],
    current: dict[str, int],
) -> list[str]:
    """The ratchet's report lines for a baseline's component
    records, mirroring the dupe half's rows: the component is
    named, never a path — the total is the entry."""
    lines = [
        f"baseline components: {rel} records {len(recorded)} "
        f"component total(s); {len(standing)} stand as recorded"
    ]
    for name, total in sorted(new.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"COMPONENT-NEW\t{total}\t{name} — a declared "
            "component's total is not in the baseline"
        )
    for name, total in sorted(grown.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"COMPONENT-GREW\t{total}\t{name} — the baseline "
            f"records {recorded[name]} bytes; growth on a "
            "banked total is new debt"
        )
    for name, banked in sorted(stale.items()):
        now = current.get(name)
        now_desc = f"{now} bytes" if now is not None else "no longer declared"
        lines.append(
            f"COMPONENT-STALE\t{name} — the baseline records "
            f"{banked} bytes, the component now stands at {now_desc}"
        )
    lines += _debt_closing_lines(
        growth=bool(new or grown), shrink=bool(stale)
    )
    return lines


def _raise_refusal_remedy(allowance: tuple[str, str] | None) -> str:
    """The remedy a never-up refusal's RESULT fields carry
    (issue #561): one plain-words line naming the way forward,
    in the refusal lines' own words, so the surface an agent
    reads at the point of failure — the RESULT line, and the
    CI summary rendered from it — names the remedy itself
    instead of leaving it in the body lines the machinery
    files into the detail log.

    With no allowance standing, the remedy is the refusal
    lines' own: trim or split the file so it measures
    within its recorded claim, or record the deliberate
    raise — the exception — in the same save with the two
    flags. With an allowance standing, the refusal was the
    allowance's own shape, and the remedy is the record
    shape it must take."""
    if allowance is None:
        return (
            'trim or split the file so it measures within '
            'its recorded claim, or record the deliberate '
            'raise — the exception — in this same save '
            'with --allow-raise "<reason>" --raise-issue '
            '#<issue>'
        )
    return (
        'state the allowance in the record shape: '
        '--allow-raise "<reason>" with the reason written, '
        'and --raise-issue #1234 naming the authorising issue'
    )


def _canon(record) -> str:
    return json.dumps(record, sort_keys=True)


def _size_raise_record_problem(record) -> str:
    """Why a raise record on a size entry cannot stand, or ""
    — the pawl's record validation: from is a byte count or
    null (a new entry), to is a byte count, the reason is
    stated, the issue is named in the form #1234."""
    if not isinstance(record, dict):
        return "it is not a record object"
    frm, to = record.get("from"), record.get("to")
    if not (frm is None or (isinstance(frm, int) and not isinstance(frm, bool))):
        return "its from is neither a byte count nor null (a new entry)"
    if not isinstance(to, int) or isinstance(to, bool):
        return "its to is not a byte count"
    if not isinstance(record.get("reason"), str) or not record["reason"].strip():
        return "it states no reason"
    if not isinstance(record.get("issue"), str) or not _ISSUE_REF.match(
        record["issue"]
    ):
        return "it names no authorising issue (in the form #1234)"
    return ""
