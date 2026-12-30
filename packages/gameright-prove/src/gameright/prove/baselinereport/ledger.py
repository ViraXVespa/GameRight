from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _missing_root
from .. import baselinejudge as _judge_mod
from ..baselines import (
    DOCS_BASELINE,
    FILE_CAP_BASELINE,
    GROWTH_LEDGER,
    SCRIPT_CAP_BASELINE,
    assemble_ledger as _assemble_ledger,
    ledger_base_problems,
)


_HEADS = {
    "current": (
        "{check} — {rel}: CURRENT — {standing} entries stand "
        "as recorded; nothing to bank"
    ),
    "bankable": (
        "{check} — {rel}: BANKABLE — {stale} entries shrank or "
        "vanished and none grew; a plain re-save banks them"
    ),
    "raise": (
        "{check} — {rel}: RAISE — {growth} entries grew or "
        "stand unrecorded; a re-save refuses them without "
        "--allow-raise and --raise-issue together"
    ),
    "defect": "{check} — {rel}: DEFECT — the owning check could not judge it",
    "unjudged": "{check} — {rel}: UNJUDGED — the owning check examined nothing here",
}


def _member_lines(check: str, rel: str, found: Found, verdict: str, counts) -> list[str]:
    head = _HEADS[verdict].format(
        check=check,
        rel=rel,
        standing=counts["standing"],
        stale=counts["stale"],
        growth=counts["growth"],
    )
    lines = [head]
    if verdict in ("defect", "unjudged"):
        lines += found.lines
    else:
        lines += [
            line
            for line in found.lines
            if line.startswith(
                ("baseline: ", "baseline dupes: ", "baseline components: ")
                + _judge_mod.MOVEMENT_PREFIXES
            )
        ]
    return lines


_SCRIPT_CAP_POPULATION = ("OVER\t", "BAND\t", "DUPE\t", "STRAY\t")


def _population_row(check: str, line: str) -> bool:
    """One of the owning check's population rows — the rows
    GR #2718's bodyform holds back in the size commands' own
    served bodies, named here for this report's diff form:
    file-cap's and docs-size's predicates are bodyform's own,
    read across the seam; script-cap's rows stand in the same
    tab form (its OVER / BAND / DUPE / STRAY rows)."""
    from ..prove.bodyform import _DOC_ROW_RE, _FILE_CAP_POPULATION

    if check == "file-cap":
        return line.startswith(_FILE_CAP_POPULATION)
    if check == "docs-size":
        return bool(_DOC_ROW_RE.search(line)) or line.startswith(
            "COMPONENT\t"
        )
    if check == "script-cap":
        return line.startswith(_SCRIPT_CAP_POPULATION)
    return False


def _member_diff_lines(
    check: str, rel: str, found: Found, verdict: str, counts
) -> tuple[list[str], int]:
    """The diff form of one member's lines (GR #2721), and the
    count of movement lines it held back. The Author's output
    principle: the default body is the verdict — the head, the
    count headers (the standing population as counts), and the
    change set as counts per movement kind; the per-record
    movement lines stand behind --all, and one member's behind
    --check. A defect or unjudged member's lines stand minus
    its population rows: its own prose is the failure's detail
    and stands; its population listing is not the defect's
    explanation."""
    head = _HEADS[verdict].format(
        check=check,
        rel=rel,
        standing=counts["standing"],
        stale=counts["stale"],
        growth=counts["growth"],
    )
    if verdict in ("defect", "unjudged"):
        return [head] + [
            line for line in found.lines if not _population_row(check, line)
        ], 0
    headers: list[str] = []
    movement: dict[str, int] = {}
    for line in found.lines:
        if line.startswith(
            ("baseline: ", "baseline dupes: ", "baseline components: ")
        ):
            headers.append(line)
            continue
        for prefix in _judge_mod.MOVEMENT_PREFIXES:
            if line.startswith(prefix):
                movement[prefix] = movement.get(prefix, 0) + 1
                break
    lines = [head] + headers
    held = sum(movement.values())
    if movement:
        parts = [
            f"{prefix.rstrip(chr(9))} {movement[prefix]}"
            for prefix in _judge_mod.MOVEMENT_PREFIXES
            if prefix in movement
        ]
        lines.append("movement: " + ", ".join(parts))
    return lines, held


def _judge_currency(root: Path) -> tuple[dict, str | None]:
    """(fields, line) — the judging install's currency
    against the tree at root, for the read's RESULT: the
    currency fields every baselines read carries, and —
    when the judge stands behind the tree, or behind its
    own repo's line — the line that names the verdicts
    above it the instrument's findings, not the tree's
    (issue #1761). Where the tree stands in another repo
    than the judge's source, the currency is the foreign
    form (issue #2876): weighed on the judge's own line,
    its standing head carried as `judge_standing_head`
    where the weighing read one. The judge is this
    command's own, derived the way the dispatch gate
    derives it; a judge that cannot be named, or whose
    provenance cannot be established, stands `unknown` in
    the field rather than silent."""
    from gameright.core import judge as _judge_mod

    identity = _judge_mod.judge_for("gameright.prove.baselinecmd")
    if identity is None:
        return {"judge_currency": "unknown"}, None
    currency, source_head, tree_head = _judge_mod.judge_currency(identity, root)
    fields: dict = {"judge_currency": currency}
    if source_head:
        fields["judge_source_head"] = source_head
    if tree_head:
        fields["tree_head"] = tree_head
    line = None
    if currency == "stale":
        line = (
            f"judge currency: STALE — the judging install's "
            f"source stands at {source_head[:8]}, behind this "
            f"tree's head {tree_head[:8]}; the verdicts above "
            "are the instrument's findings, not the tree's — "
            "refresh the install from its source checkout "
            "before weighing them (issue #1761)."
        )
    elif currency.startswith("foreign-"):
        standing = _judge_mod.source_standing_head(identity)
        if standing:
            fields["judge_standing_head"] = standing
        if currency == "foreign-stale":
            line = (
                f"judge currency: STALE on its own line — "
                f"the judging install's source stands at "
                f"{source_head[:8]}, behind its own repo's "
                f"standing head {standing[:8] if standing else 'unread'}; "
                f"this tree stands in another repo (its head "
                f"{tree_head[:8]}), so the verdicts above "
                "are the instrument's findings, not the "
                "tree's — refresh the install from its "
                "source checkout before weighing them "
                "(issue #1761)."
            )
    return fields, line


def _recorded_count(root: Path, rel: str) -> int | None:
    """Entries the baseline file at rel records, or None when
    it cannot be read as the list of records the writers write."""
    import json

    try:
        records = json.loads((root / rel).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return len(records) if isinstance(records, list) else None


def _ledger_report(
    root: Path,
    *,
    assemble_ref: str | None = None,
    base_ref: str | None = None,
) -> Found:
    """The growth-ledger modes of the baselines command
    (issue #760): the judgement of the standing ledger
    against a ref, or the landing assembly against it.
    A tree carrying no ledger is an INFO: the mechanism
    serves repos that declare one, and nothing was owed."""
    if not (root / GROWTH_LEDGER).is_file():
        return Found(
            lines=[
                f"growth ledger: no ledger stands in this tree "
                f"({GROWTH_LEDGER}) — the mechanism serves "
                "repos that declare one, so nothing was owed, "
                "and nothing was judged or written."
            ],
            fields={"ledger": 0},
        )
    if assemble_ref is not None:
        appended, problems = _assemble_ledger(root, assemble_ref)
        fields = {
            "ledger": 1,
            "ledger_base": assemble_ref,
            "ledger_appended": len(appended),
        }
        if problems:
            return Found(
                lines=[
                    "growth ledger: the assembly at landing "
                    "refused, and nothing was written:"
                ] + problems,
                status="FAIL",
                fields={**fields, "ledger_problems": len(problems)},
            )
        lines = [
            f"growth ledger: appended {record['baseline']}: "
            f"{record['path']} {record['from']} -> {record['to']} "
            f"— {record['reason']} ({record['issue']})"
            for record in appended
        ]
        lines.append(
            f"growth ledger: {len(appended)} record(s) "
            f"assembled at landing against {assemble_ref} and "
            f"appended to {GROWTH_LEDGER}; every upward move "
            "between the base and this tree now carries its "
            "record, and every record its move."
            if appended
            else f"growth ledger: the ledger stands current "
            f"against {assemble_ref} — every upward move "
            "already carries its record; nothing was appended."
        )
        return Found(lines=lines, status="PASS", fields=fields)
    problems = ledger_base_problems(root, base_ref)
    fields = {
        "ledger": 1,
        "ledger_base": base_ref,
        "ledger_problems": len(problems),
    }
    if problems:
        return Found(lines=problems, status="FAIL", fields=fields)
    return Found(
        lines=[
            f"growth ledger: judged against {base_ref} — "
            "every upward move carries its record, every "
            "record its move, and the history stands "
            "append-only."
        ],
        status="PASS",
        fields=fields,
    )
