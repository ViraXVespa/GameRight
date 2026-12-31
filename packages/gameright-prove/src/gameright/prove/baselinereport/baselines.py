from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _missing_root
from .. import baselinejudge as _judge_mod
from .. import baselinerecords
from ..baselines import (
    DOCS_BASELINE,
    FILE_CAP_BASELINE,
    GROWTH_LEDGER,
    SCRIPT_CAP_BASELINE,
    assemble_ledger as _assemble_ledger,
    ledger_base_problems,
)
from ..ruleset import gate_off, PROVE_RULES_FILE, prove_ruleset
from .ledger import (
    _judge_currency,
    _ledger_report,
    _member_diff_lines,
    _member_lines,
    _recorded_count,
)


def _office_standings(root: Path, check: str, rel: str):
    """(lines, fields) — the judging office's standings for
    one member (GR #2968), or ([], {}) where the tree's
    records do not stand in the baselines database: the repo
    stands in no schema, the database cannot be reached (the
    read falls back to its standing form, basedb's rule), or
    no rows stand while record files do (a pre-crossing tree,
    whose files are the record). The standings are the
    database's own derivation — the schema's standings view,
    over the landed population, as the fold views carry the
    landed fold: a branch's unlanded claims are not the
    office's standings. The lines name the carried raises
    standing for the weekly consolidation act's judgement —
    the act's intake, stated as records, never as a verdict:
    a read does not fail on a carry, and no field here judges
    one."""
    from ..basedb import store as _store

    repo = _store.crossed_repo(root)
    if repo is None:
        return [], {}
    conn = _store.connect()
    if conn is None:
        return [], {}
    try:
        schema = _store._schema.SCHEMAS[repo]
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM information_schema.schemata "
                "WHERE schema_name = %s",
                (schema,),
            )
            if cur.fetchone() is None:
                # The server stands but this repo's schema was
                # never stood on it: the tree is pre-crossing
                # there, and its files are the record.
                return [], {}
            cur.execute(
                "SELECT 1 FROM information_schema.views "
                "WHERE table_schema = %s AND table_name = 'standings'",
                (schema,),
            )
            if cur.fetchone() is None:
                # The schema stands but the office's view does
                # not: the server's schema predates the office's
                # landing, and the tree's files are the read
                # until the schema apply carries the view.
                return [], {}
            cur.execute(
                f"SELECT key_kind, key_name, carried_to, "
                f"carried_issue FROM {schema}.standings "
                "WHERE baseline = %s",
                (rel,),
            )
            rows = [
                {
                    "key_kind": key_kind,
                    "key_name": key_name,
                    "carried_to": carried_to,
                    "carried_issue": carried_issue,
                }
                for key_kind, key_name, carried_to, carried_issue
                in cur.fetchall()
            ]
    finally:
        conn.close()
    if not rows and baselinerecords.records_stand(root, rel):
        return [], {}
    carried = [row for row in rows if row["carried_to"] is not None]
    if not carried:
        return [], {}
    lines = [
        f"{check}: {len(carried)} carried raise(s) stand for "
        "the weekly consolidation act to judge: "
        + "; ".join(
            f"{row['key_name']} carried to {row['carried_to']} "
            f"by {row['carried_issue']}"
            for row in carried
        )
    ]
    fields = {f"{check.replace('-', '_')}_carried": len(carried)}
    return lines, fields


def baselines_report(
    root: Path,
    *,
    save: bool = False,
    allowance: tuple[str, str] | None = None,
    landing_with: str | None = None,
    assemble_ledger: str | None = None,
    ledger_base: str | None = None,
    render: bool = False,
    detail: bool = False,
    only: str | None = None,
    whole_tree_save: bool = False,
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
    baseline (the check examined nothing) is not derived.

    The save's form is named, never inferred (issue #2887):
    the plain save is the scoped form — each member's save
    judges against the claims standing in the change and
    writes only that change's records — and the whole-tree
    form, the population written in one pass, stands only
    where whole_tree_save names it: the weekly consolidation
    act's chartered invocation, through the command's
    --whole-tree-save flag. The act's form stands in the
    report's own fields and lines, so the two forms read
    differently at the invocation."""
    if not root.is_dir():
        return _missing_root(root, "baselines to judge")
    if assemble_ledger is not None or ledger_base is not None:
        return _ledger_report(
            root, assemble_ref=assemble_ledger, base_ref=ledger_base
        )
    standing = _judge_mod.standing_members(root)
    if only is not None:
        # The scoped read (GR #2721): the named member's block
        # whole, under its own verdict. The handler validated
        # the name against this same standing set.
        standing = [member for member in standing if member[0] == only]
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
    if save and landing_with is None:
        # The save's form, named in the act's own output
        # (issue #2887): a reader of the report — the seat
        # that invoked it, the weekly act's record — reads
        # which form wrote, not only what it wrote. The
        # landing derivation names itself by its own field
        # and stands outside this pair.
        fields["save_form"] = "whole-tree" if whole_tree_save else "scoped"
        lines.append(
            "save form: whole-tree — the whole-population "
            "form, every standing baseline's moves written "
            "in one pass; this form stands only in the "
            "weekly consolidation act's course, invoked by "
            "name (--whole-tree-save)."
            if whole_tree_save
            else "save form: scoped — each save judges "
            "against the claims standing in this change and "
            "writes only this change's records; the "
            "whole-population form stands only under "
            "--whole-tree-save, the weekly consolidation "
            "act's invocation."
        )
    if landing_with is not None:
        fields["landing_with"] = landing_with
    if only is not None:
        fields["check"] = only
    held_movement = 0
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
        if gate_off(root, check)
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
        if not save and not detail and only is None:
            # The read's default body is the diff form
            # (GR #2721): the verdict, the population as
            # counts, the change set as counts per kind. The
            # whole form (--all) and the scoped form (--check)
            # compose the member's lines whole.
            member_lines, held = _member_diff_lines(
                check, rel, judged, verdict, counts
            )
            lines += member_lines
            held_movement += held
        else:
            lines += _member_lines(check, rel, judged, verdict, counts)
        if not save:
            standing_claims, claims_problem = baselinerecords.claims_standing(
                root, rel
            )
            if claims_problem:
                lines.append(f"{check}: {claims_problem}")
                clean = False
            elif standing_claims:
                # The chain's verdict is the landing
                # act's; a read names claims standing
                # unchained wherever it finds them — in a
                # branch that is the conforming state, and
                # on a landed tree it is the signal that
                # the landing act has not chained them.
                fields[f"{key}_claims"] = len(standing_claims)
                lines.append(
                    f"{check}: {len(standing_claims)} claim(s) "
                    f"stand unchained for {rel} — they chain "
                    "at the landing, in landing order; a "
                    "landed tree does not stand so."
                )
            office_lines, office_fields = _office_standings(root, check, rel)
            lines += office_lines
            fields.update(office_fields)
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
            check, root, pair, landing_with=landing_with,
            whole_tree_save=whole_tree_save,
        )
        if result.status != "PASS":
            refusal = result.fields.get("error")
            if refusal:
                # The refusal's species, named in the fields
                # (issue #2841): a reading consumer — the
                # generated-surfaces verify read in its
                # change form — adjudicates the baselines
                # surface on it, telling the raise alone from
                # a defect. The save act's own verdict stands
                # exactly as it stood; only the record gains
                # the name.
                fields[f"{key}_refusal"] = refusal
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
                (
                    "baseline: wrote",
                    "baseline: claimed",
                    "baseline: re-derived at landing",
                )
            )
        ]
        lines += wrote or [f"{check}: the re-save wrote {rel}."]
        if landing_with is not None and allowance is not None:
            # The landing wrote under a raise pair (the
            # composition act's carry, GR #2932): name
            # the pair in the report, so the cycle's
            # record states what the entries carry —
            # any growth beyond the landing's recorded
            # claims stands on its entries as recorded
            # raises under this pair, for the weekly
            # consolidation act to judge.
            lines.append(
                f"{check}: the derivation wrote under "
                f"the raise pair ({allowance[0]}; "
                f"{allowance[1]}) — growth beyond the "
                "landing's recorded claims stands "
                "carried on its entries as recorded "
                "raises under that pair."
            )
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
            standing_claims, _claims_problem = (
                baselinerecords.claims_standing(root, rel)
            )
            if landing_with is None and standing_claims:
                # The in-branch save over a records-form
                # baseline banks nothing: it claims. The
                # re-judgement reads CURRENT because the
                # fold applies the claims; the state the
                # report names is the claimed one, chained
                # at the landing.
                fields[key] = "claimed"
                lines.append(
                    f"{check}: re-judged after the save — "
                    "CURRENT; the claimed sizes stand as "
                    "claims, chained at the landing."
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
    if status == "PASS" and not save and tally["raise"]:
        # A baseline that reads RAISE is not current, whatever
        # the gate's state: the read says so (issue #1942).
        status = "INFO"
        lines.append(
            f"{tally['raise']} baseline(s) read RAISE: the read is "
            "not a PASS while a baseline is not current."
        )
    if held_movement:
        lines.append(
            "population: the whole record set stands behind "
            "--all; one member's movement stands behind "
            "--check <name>."
        )
    return Found(lines=lines, status=status, fields=fields)
