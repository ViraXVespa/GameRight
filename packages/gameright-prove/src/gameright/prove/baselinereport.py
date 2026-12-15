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
"""
from __future__ import annotations

from pathlib import Path

from gameright.core.found import Found, _missing_root

from . import baselinejudge as _judge_mod
from .baselines import DOCS_BASELINE, FILE_CAP_BASELINE, SCRIPT_CAP_BASELINE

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
            if line.startswith(("baseline: ", "baseline dupes: ") + _judge_mod.MOVEMENT_PREFIXES)
        ]
    return lines


def _recorded_count(root: Path, rel: str) -> int | None:
    """Entries the baseline file at rel records, or None when
    it cannot be read as the list of records the writers write."""
    import json

    try:
        records = json.loads((root / rel).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return len(records) if isinstance(records, list) else None


def baselines_report(
    root: Path,
    *,
    save: bool = False,
    allowance: tuple[str, str] | None = None,
) -> Found:
    """The re-save operation over a tree's standing baselines:
    classify every one, and under --save bank what is bankable,
    refuse what raises without its pair, and re-judge every
    save before calling it banked."""
    if not root.is_dir():
        return _missing_root(root, "baselines to judge")
    standing = _judge_mod.standing_members(root)
    if not standing:
        return Found(
            lines=[
                "No prove size baselines stand in this tree "
                f"({FILE_CAP_BASELINE}, {DOCS_BASELINE}, "
                f"{SCRIPT_CAP_BASELINE}): there is no recorded "
                "debt for the re-save discipline to judge, so "
                "nothing was examined and this is not a PASS."
            ],
            fields={"baselines": 0},
        )
    lines: list[str] = []
    fields: dict = {"baselines": len(standing)}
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
            clean = clean and verdict == "current"
            continue
        if verdict == "current":
            lines.append(f"{check}: nothing to bank; no save run.")
            continue
        if verdict in ("defect", "unjudged"):
            lines.append(f"{check}: no save attempted — the baseline was not judged.")
            clean = False
            continue
        pair = allowance if verdict == "raise" else None
        result = _judge_mod.save(check, root, pair)
        if result.status != "PASS":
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
        wrote = [line for line in result.lines if line.startswith("baseline: wrote")]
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
    fields.update(tally)
    if save:
        fields.update({"saved": saved, "refused": refused})
    return Found(lines=lines, status="PASS" if clean else "FAIL", fields=fields)


def baselines_cmd(ctx) -> tuple[str, dict]:
    """The registry handler: the raise pair is validated at the
    boundary, in the #472 shape — a pair, and only with --save;
    a half-pair or a pair with no save refuses before any write."""
    from .prove import _emit, _root

    save_flag = bool(getattr(ctx.args, "save", False))
    reason = getattr(ctx.args, "allow_raise", None)
    issue = getattr(ctx.args, "raise_issue", None)
    allowance = None
    if reason is not None or issue is not None:
        if not save_flag:
            return _emit(
                ctx,
                Found(
                    lines=[
                        "--allow-raise authorises a re-save's "
                        "upward moves and records them on the "
                        "entries it moves; without --save there "
                        "is no re-save for it to authorise. "
                        "Nothing was written."
                    ],
                    status="FAIL",
                    fields={"error": "allow-raise-without-save"},
                ),
            )
        if reason is None or issue is None:
            return _emit(
                ctx,
                Found(
                    lines=[
                        "--allow-raise and --raise-issue are a "
                        "pair: the reason the raise is deliberate "
                        "and the issue that authorises it are "
                        "both recorded on the entry. Supply both. "
                        "Nothing was written."
                    ],
                    status="FAIL",
                    fields={"error": "allow-raise-incomplete"},
                ),
            )
        allowance = (reason, issue)
    return _emit(
        ctx,
        baselines_report(_root(ctx), save=save_flag, allowance=allowance),
    )
