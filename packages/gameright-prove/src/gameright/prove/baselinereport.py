"""baselines — the re-save report and save (issue #725).

The report half of the mechanized re-save operation (the
classification lives in baselinejudge.py): one verdict line
per standing baseline, the owning check's own baseline rows
beneath it — its summary lines and every movement row — so
the classification is read in the check's own words, never
re-derived here.

With --save the command also performs the protocol the
skill's prose carried: bankable baselines are re-saved
through each owning check's own --save-baseline path; raise
baselines are saved only under the --allow-raise /
--raise-issue pair — and without it the owning save is run
so its own refusal, in its own words, is the report — and
every saved baseline is re-judged before it is called
banked, so the verdict after a save is the re-measurement's,
not the save's say-so. A tree with no standing baselines is
an INFO: nothing was examined, and that is not a PASS
(issue #64's rule, carried to the set).

With --save --landing-with REF the saves are #661's
landing derivations, for every judged baseline (issue
#735): the re-derivation stands on the ordinary landing
path, not only on the watcher's reconcile path.

Two further modes serve a tree that declares a growth
ledger (issue #760): --ledger-base REF judges the
standing ledger against the ref (the pawl's
adjudications, as a read), and --assemble-ledger REF
performs the landing assembly against the ref (the
records appended, or the refusal). A tree carrying no
ledger is told nothing was owed, in an INFO.

A member whose owning check's gate the tree's prove
ruleset stands down (issue #1751: `gate: off` on the
check's entry) keeps its verdict in the read — bankable
and raise stand named in full, and the fields' tallies
stay the measurement's own — and its non-currency does
not fail the read: the line after its verdict names the
configuration, and the run's fields carry the members
under gate_off. A defect or an unjudged member still
fails the read under a stood-down gate: those are the
instrument failing to measure, not a size verdict, and
measurement is what stays on. The save forms are acts,
not gates, and stand exactly as they stood.

The render form (issue #1943) is the derivation as a
render invokes it — the generated-surfaces render, whose
baselines surface is this derivation. A render is not
the save act: where a member's gate stands down and its
derivation refuses on the raise alone (the owning save's
own `baseline-raise-refused`), the render reports the
growth as a measurement in the read's gate_off form —
nothing is written, the composed surface stands as the
committed one stands, and the member's field reads
`measured`, never `refused`. A defect or an unjudged
member still fails the render, and a member whose gate
stands on refuses exactly as the save act refuses.

The read also carries its judging install's currency
(issue #1761): the fields `judge_currency` (current /
stale / unknown), and `judge_source_head` / `tree_head`
where the heads can be read — the standing provenance
weighed by `gameright.core.judge.judge_currency`. A
stale judge's member verdicts stand as measured (the
measurement is untouched), and the line after them names
the finding the instrument's, not the tree's: a consumer
weighing this read — the size-sweep trigger is the
standing one — treats a stale verdict as an instrument
finding and never as a baseline defect against the tree.
A judge whose provenance cannot be established stands
`unknown` in the field, never silently current.
"""
from __future__ import annotations

from pathlib import Path

from gameright.core.found import Found, _missing_root

from . import baselinejudge as _judge_mod
from .baselines import (
    DOCS_BASELINE,
    FILE_CAP_BASELINE,
    GROWTH_LEDGER,
    SCRIPT_CAP_BASELINE,
    assemble_ledger as _assemble_ledger,
    ledger_base_problems,
)
from .ruleset import PROVE_RULES_FILE, prove_ruleset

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


def _judge_currency(root: Path) -> tuple[dict, str | None]:
    """(fields, line) — the judging install's currency
    against the tree at root, for the read's RESULT: the
    currency fields every baselines read carries, and —
    when the judge stands behind the tree — the line that
    names the verdicts above it the instrument's findings,
    not the tree's (issue #1761). The judge is this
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


def baselines_report(
    root: Path,
    *,
    save: bool = False,
    allowance: tuple[str, str] | None = None,
    landing_with: str | None = None,
    assemble_ledger: str | None = None,
    ledger_base: str | None = None,
    render: bool = False,
) -> Found:
    """The re-save operation over a tree's standing baselines:
    classify every one, and under --save bank what is bankable,
    refuse what raises without its pair, and re-judge every
    save before calling it banked. Under landing_with the
    save is the landing derivation instead (issue #735):
    every judged baseline is re-derived over the merged tree
    — current, bankable and raise alike, and one whose
    working copy the merge left unreadable, whose claims the
    derivation reads out of git — and only an unjudged
    baseline (the check examined nothing) is not derived."""
    if not root.is_dir():
        return _missing_root(root, "baselines to judge")
    if assemble_ledger is not None or ledger_base is not None:
        return _ledger_report(
            root, assemble_ref=assemble_ledger, base_ref=ledger_base
        )
    standing = _judge_mod.standing_members(root)
    if not standing:
        currency_fields, currency_line = _judge_currency(root)
        lines = [
            "No prove size baselines stand in this tree "
            f"({FILE_CAP_BASELINE}, {DOCS_BASELINE}, "
            f"{SCRIPT_CAP_BASELINE}): there is no recorded "
            "debt for the re-save discipline to judge, so "
            "nothing was examined and this is not a PASS."
        ]
        if currency_line is not None:
            lines.append(currency_line)
        return Found(
            lines=lines,
            fields={"baselines": 0, **currency_fields},
        )
    lines: list[str] = []
    fields: dict = {"baselines": len(standing)}
    if landing_with is not None:
        fields["landing_with"] = landing_with
    # The members whose owning check's gate the tree's
    # ruleset stands down (issue #1751): their bankable /
    # raise verdicts are measured, not blocking, in the
    # read form. An unreadable ruleset stands no gate
    # down — the docs member's own judge refuses over it
    # as a defect in that case, in its own words.
    rules, _rules_problem = prove_ruleset(root)
    gate_offs = {
        check
        for check, _rel in standing
        if rules is not None and rules.get(check, {}).get("gate") == "off"
    }
    gate_off_members: list[str] = []
    measured: list[str] = []
    tally = {"current": 0, "bankable": 0, "raise": 0, "defect": 0, "unjudged": 0}
    saved = refused = 0
    clean = True
    for check, rel in standing:
        judged = _judge_mod.judge(check, root)
        verdict, counts = _judge_mod.classify(judged)
        tally[verdict] += 1
        key = check.replace("-", "_")
        fields[key] = verdict
        lines += _member_lines(check, rel, judged, verdict, counts)
        if not save:
            if verdict in ("bankable", "raise") and check in gate_offs:
                gate_off_members.append(check)
                lines.append(
                    f"{check}: gate off by configuration "
                    f"({PROVE_RULES_FILE}) — the verdict above "
                    "is measured, not blocking; this "
                    "baseline's non-currency does not fail "
                    "the read."
                )
            else:
                clean = clean and verdict == "current"
            continue
        if landing_with is None and verdict == "current":
            lines.append(f"{check}: nothing to bank; no save run.")
            continue
        if verdict == "unjudged" or (
            landing_with is None and verdict == "defect"
        ):
            lines.append(f"{check}: no save attempted — the baseline was not judged.")
            clean = False
            continue
        pair = (
            allowance
            if verdict == "raise" or landing_with is not None
            else None
        )
        result = _judge_mod.save(
            check, root, pair, landing_with=landing_with
        )
        if result.status != "PASS":
            if (
                render
                and check in gate_offs
                and result.fields.get("error") == "baseline-raise-refused"
            ):
                # The render form (issue #1943): the gate
                # stands down and the derivation refused on
                # the raise alone — the growth is reported
                # as a measurement, nothing is written, and
                # the composed surface stands as the
                # committed one stands.
                measured.append(check)
                fields[key] = "measured"
                lines.append(
                    f"{check}: the derivation refused the "
                    "raise and nothing was written for this "
                    "baseline:"
                )
                lines += [
                    line
                    for line in result.lines
                    if not line.startswith(("OVER\t", "BAND\t", "DUPE\t"))
                ]
                lines.append(
                    f"{check}: gate off by configuration "
                    f"({PROVE_RULES_FILE}) — the growth above "
                    "is measured, not blocking; this render "
                    "does not refuse it."
                )
                continue
            refused += 1
            clean = False
            fields[key] = "refused"
            lines.append(
                f"{check}: the re-save was refused and nothing "
                "was written for this baseline:"
            )
            lines += [
                line
                for line in result.lines
                if not line.startswith(("OVER\t", "BAND\t", "DUPE\t"))
            ]
            continue
        saved += 1
        wrote = [
            line
            for line in result.lines
            if line.startswith(
                ("baseline: wrote", "baseline: re-derived at landing")
            )
        ]
        lines += wrote or [f"{check}: the re-save wrote {rel}."]
        again, again_counts = _judge_mod.classify(_judge_mod.judge(check, root))
        if again == "unjudged" and _recorded_count(root, rel) == 0:
            # The save banked the baseline to empty (its last
            # entry vanished) and the check now examines
            # nothing, so it returns no baseline fields to
            # classify. The written artefact is the evidence:
            # nothing recorded, nothing standing over.
            again = "current"
            lines.append(
                f"{check}: the banked baseline records no "
                "entries and nothing stands over the cap."
            )
        if again != "current":
            clean = False
            fields[key] = "unverified"
            lines.append(
                f"{check}: the save reported success but the "
                f"re-judgement reads {again.upper()} "
                f"({again_counts['growth']} growth, "
                f"{again_counts['stale']} stale) — the banked "
                "state does not stand as recorded, so this "
                "baseline is not verified."
            )
        else:
            fields[key] = "banked"
            lines.append(
                f"{check}: re-judged after the save — CURRENT; "
                "the banked sizes stand as recorded debt."
            )
            if landing_with is not None:
                lines.append(
                    f"{check}: the derivation stands "
                    "idempotent — the writer verified it a "
                    "fixed point before writing."
                )
    fields.update(tally)
    if gate_off_members:
        fields["gate_off"] = ",".join(gate_off_members)
    if measured:
        fields["measured"] = ",".join(measured)
    if save:
        fields.update({"saved": saved, "refused": refused})
    currency_fields, currency_line = _judge_currency(root)
    fields.update(currency_fields)
    if currency_line is not None:
        lines.append(currency_line)
    status = "PASS" if clean else "FAIL"
    if status == "PASS" and tally["raise"]:
        # A baseline that reads RAISE is not current, whatever
        # the gate's state: the read says so (issue #1942).
        status = "INFO"
        lines.append(
            f"{tally['raise']} baseline(s) read RAISE: the read is "
            "not a PASS while a baseline is not current."
        )
    return Found(lines=lines, status=status, fields=fields)
