from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
from gameright.prove import baselinerecords
from gameright.prove.baselines import _landing_cap_payload, _load_cap_baseline, _store_baseline, _write_cap_baseline, _write_cap_baseline_at_landing, change_claims, landing_claims
from gameright.prove.ruleset import prove_ruleset


def _script_cap_save(
    allow_raise: tuple[str, str] | None,
    dupe_map: dict[str, list[str]],
    fields: dict,
    landing_with: str | None,
    lines: list[str],
    measured: dict[str, int],
    over_map: dict[str, int],
    problem,
    root: Path,
    save_baseline: str | None,
    stray: list[str],
    whole_tree_save: bool = False,
):
    """Write the baseline when asked; the answer comes back as the Found to return."""
    if save_baseline:
        defect: list[str] = []
        scoped_save = False
        if landing_with is not None:
            claims, problem = landing_claims(
                root, save_baseline, landing_with
            )
            if problem:
                return Found(
                    lines=lines + [problem],
                    status="FAIL",
                    fields={
                        **fields,
                        "error": "landing-claims-unreadable",
                        "baseline": save_baseline,
                        "landing_with": landing_with,
                    },
                )
            refused, defect = _write_cap_baseline_at_landing(
                root, save_baseline, over_map, dupe_map, claims,
                allowance=allow_raise,
                measured=measured,
            )
        elif whole_tree_save:
            # The whole-tree form, as in file-cap: it stands
            # only where the weekly consolidation act's
            # charter invokes it — the baselines report's
            # whole-population invocation carries this
            # flag, named by --whole-tree-save (issues
            # #2841, #2887).
            refused = _write_cap_baseline(
                root, save_baseline, over_map, dupe_map,
                allowance=allow_raise,
                measured=measured,
            )
        else:
            # The scoped save (issue #2841), as in file-cap:
            # judged against the union of the claims standing
            # in this change, never the whole tree's growth;
            # the plain writer only where no claim stands
            # anywhere — an introduction — or in the weekly
            # act's chartered course through the report's save.
            _rules, _rules_problem = prove_ruleset(root)
            _ref = (
                _rules.get("script-cap", {}).get("change_base")
                if _rules
                else None
            )
            claims, problem = change_claims(root, save_baseline, _ref)
            if problem:
                return Found(
                    lines=lines + [problem],
                    status="FAIL",
                    fields={
                        **fields,
                        "error": "change-claims-unreadable",
                        "baseline": save_baseline,
                    },
                )
            scoped_save = claims is not None
            if claims is None:
                refused = _write_cap_baseline(
                    root, save_baseline, over_map, dupe_map,
                    allowance=allow_raise,
                    measured=measured,
                )
            else:
                # The derivation's computation with the
                # in-branch store, as in file-cap: judged
                # against the union, written as this
                # change's claims; chaining stands at the
                # landing.
                _payload, refused, defect = _landing_cap_payload(
                    save_baseline, claims, over_map, dupe_map,
                    allowance=allow_raise,
                    measured=measured,
                )
                if _payload is not None:
                    try:
                        _store_baseline(root, save_baseline, _payload)
                    except ValueError as exc:
                        refused = [str(exc)]
        if defect:
            return Found(
                lines=lines + defect + ["Nothing was written."],
                status="FAIL",
                fields={
                    **fields,
                    "error": "landing-derivation-not-idempotent",
                    "baseline": save_baseline,
                    "landing_with": landing_with,
                },
            )
        if refused:
            return Found(
                lines=lines + refused + ["Nothing was written."],
                status="FAIL",
                fields={
                    **fields,
                    "error": "baseline-raise-refused",
                    "baseline": save_baseline,
                },
            )
        # The written baseline's own count of size entries,
        # as in file-cap (issue #924).
        written_sizes, _w_dupes, _w_comps, _w_problem = (
            _load_cap_baseline(root, save_baseline)
        )
        written = len(written_sizes or {})
        if landing_with is not None:
            lines.append(
                f"baseline: re-derived at landing with "
                f"{landing_with} — wrote {written} standing "
                f"script(s) and {len(dupe_map)} duplicate "
                f"basename(s) to {save_baseline} from the merged "
                "tree's measurements, judged against the two "
                "landings' recorded claims, and verified "
                "idempotent before writing"
            )
        elif scoped_save and baselinerecords.records_stand(
            root, save_baseline
        ):
            lines.append(
                f"baseline: claimed {written} standing "
                f"script(s) and {len(dupe_map)} duplicate basename(s) "
                f"for {save_baseline} — derived against the "
                "union of the claims standing in this change; "
                "the claims stand unchained and chain at the "
                "landing"
            )
        elif scoped_save:
            lines.append(
                f"baseline: derived against the claims "
                f"standing in this change — wrote {written} standing "
                f"script(s) and {len(dupe_map)} duplicate "
                f"basename(s) to {save_baseline} from the tree's "
                "measurements, judged against the union of "
                "the change's recorded claims, and verified "
                "idempotent before writing"
            )
        elif baselinerecords.records_stand(root, save_baseline):
            lines.append(
                f"baseline: claimed {written} standing "
                f"script(s) and {len(dupe_map)} duplicate basename(s) "
                f"for {save_baseline} — the claims stand "
                "unchained and chain at the landing; no "
                "baseline file was written"
            )
        else:
            lines.append(
                f"baseline: wrote {written} standing "
                f"script(s) and {len(dupe_map)} duplicate basename(s) "
                f"to {save_baseline}"
            )
        if stray:
            lines.append(
                "The baseline does not cover stray files; the strays "
                "above are not baselined and still fail."
            )
        save_fields = {
            **fields,
            "baseline": save_baseline,
            "baselined": written,
            "dupes_baselined": len(dupe_map),
        }
        if landing_with is not None:
            save_fields["landing_with"] = landing_with
        if scoped_save:
            save_fields["save_form"] = "scoped"
        return Found(
            lines=lines,
            status="FAIL" if stray else "PASS",
            fields=save_fields,
        )
    return problem

