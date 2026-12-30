"""baselinejudge — the re-save classification (issue #725).

The bundled re-save-baseline skill carried its operation as
prose: a fixed mapping (three size checks to their three
baseline files), a deterministic classification (recorded size
vs standing size), and a named save protocol. The shape audit
stated it mechanical, in the class of the type case
attach-and-verify-mcp (issue #717): deterministic comparisons
carried as agent prose. This module is the classification half
of the mechanization — baselinereport/ carries the report
and the save — and it performs the comparisons itself: for
every baseline that stands in the tree it runs the owning
check's own judgement and classifies every entry from the
check's own fields, in the vocabulary the three checks share
(baselines._baseline_fields / _dupe_baseline_fields).

The judgements are the checks' canonical invocations:
file-cap bare; docs-size under the tree's prove-ruleset tiers
(the judgement its own save command runs — a standing docs
baseline in a tree whose ruleset cannot judge is a defect or
an unjudged, in plain words); script-cap through a lazy read
of the Godot toolset (bot-status's discipline: an absent
toolset degrades its member to a plain-words unjudged, never
a silent pass).

The verdicts, one per standing baseline:

  current   every entry stands as recorded; nothing to bank.
  bankable  entries shrank or vanished and none grew: a plain
            re-save banks them.
  raise     entries grew or stand unrecorded: a re-save is
            refused without the --allow-raise / --raise-issue
            pair.
  defect    the check could not judge (an unreadable baseline,
            an unusable ruleset) — its own lines are relayed.
  unjudged  the check examined nothing, or its toolset is not
            installed: the baseline stands unjudged, named,
            never acquitted.
"""
from __future__ import annotations

import importlib
from pathlib import Path

from gameright.core.found import Found

from . import baselinerecords
from .baselines import DOCS_BASELINE, FILE_CAP_BASELINE, SCRIPT_CAP_BASELINE
from .docssize import docs_size
from .filecap import file_cap
from .ruleset import prove_ruleset

MEMBERS = (
    ("file-cap", FILE_CAP_BASELINE),
    ("docs-size", DOCS_BASELINE),
    ("script-cap", SCRIPT_CAP_BASELINE),
)

MOVEMENT_PREFIXES = (
    "NEW\t",
    "GREW\t",
    "STALE\t",
    "DUPE-NEW\t",
    "DUPE-GREW\t",
    "DUPE-STALE\t",
    "COMPONENT-NEW\t",
    "COMPONENT-GREW\t",
    "COMPONENT-STALE\t",
)


def script_cap_fn():
    """The Godot toolset's script_cap, or None when the toolset
    is not installed — the lazy read bot-status generalised."""
    try:
        module = importlib.import_module("gameright.godot.prove")
    except ImportError:
        return None
    return getattr(module, "script_cap", None)


def docs_judge(
    root: Path, *, save: bool = False, allowance=None, landing_with=None,
    whole_tree_save: bool = False,
) -> Found:
    """docs-size the way its own command runs it, judging or
    saving under the tree's declared tiers."""
    rules, problem = prove_ruleset(root)
    if problem:
        return Found(
            lines=[
                "docs-size: the tree's prove ruleset could not "
                f"be used: {problem}",
                "A size baseline records the debt the ruleset's "
                "tiers judge; fix the ruleset (or remove it) "
                "before judging one. Nothing was judged.",
            ],
            status="FAIL",
            fields={"error": "prove-rules-unusable"},
        )
    if rules is None:
        return Found(
            lines=[
                "docs-size: this tree declares no prove ruleset, "
                "so its docs are judged under no tiers and the "
                "standing docs baseline records debt no standing "
                "ruleset judges. Declare the ruleset, or remove "
                "the baseline. Nothing was judged.",
            ],
            fields={"unjudged": "no-ruleset"},
        )
    entry = rules["docs-size"]
    if save:
        return docs_size(
            root,
            limit=entry["limit"],
            tiers=entry["tiers"],
            components=entry["components"],
            save_baseline=DOCS_BASELINE,
            allow_raise=allowance,
            landing_with=landing_with,
            whole_tree_save=whole_tree_save,
        )
    return docs_size(
        root,
        limit=entry["limit"],
        tiers=entry["tiers"],
        components=entry["components"],
    )


def judge(check: str, root: Path) -> Found:
    """One baseline's owning check, run bare."""
    if check == "file-cap":
        return file_cap(root)
    if check == "docs-size":
        return docs_judge(root)
    script_cap = script_cap_fn()
    if script_cap is None:
        return Found(
            lines=[
                "script-cap: the Godot toolset (gameright-godot) "
                "is not installed, so the standing script-cap "
                "baseline could not be judged here. Install the "
                "toolset to judge it. Nothing was judged.",
            ],
            fields={"unjudged": "toolset-absent"},
        )
    return script_cap(root)


def save(
    check: str, root: Path, allowance, landing_with=None,
    whole_tree_save: bool = False,
) -> Found:
    """One baseline's re-save, through the owning check's own
    --save-baseline path — the only write route there is.
    With landing_with naming a merge's incoming ref the save
    is the check's landing derivation (issue #735): the same
    route, its derivation form. The plain route is the
    scoped form (issue #2841): the save judges against the
    claims standing in the change and writes only that
    change's records. The whole-tree form — the population
    written in one pass — stands only where a caller names
    it in so many words (issue #2887): the baselines
    report's whole-population invocation, the weekly
    consolidation act's charter, through the command's
    --whole-tree-save flag. It is never inferred from the
    absence of a landing: a save that does not name it
    cannot reach it."""
    whole_tree = whole_tree_save
    if check == "file-cap":
        return file_cap(
            root,
            save_baseline=FILE_CAP_BASELINE,
            allow_raise=allowance,
            landing_with=landing_with,
            whole_tree_save=whole_tree,
        )
    if check == "docs-size":
        return docs_judge(
            root, save=True, allowance=allowance, landing_with=landing_with,
            whole_tree_save=whole_tree,
        )
    return script_cap_fn()(
        root,
        save_baseline=SCRIPT_CAP_BASELINE,
        allow_raise=allowance,
        landing_with=landing_with,
        whole_tree_save=whole_tree,
    )


def classify(found: Found) -> tuple[str, dict]:
    """(verdict, counts) of one judged baseline, from the owning
    check's own fields: growth is the new and grown entries of
    every part (sizes, dupes, and the component tier's totals),
    stale the shrunk, vanished and resolved."""
    counts = {
        "standing": int(found.fields.get("baselined", 0))
        + int(found.fields.get("dupes_baselined", 0))
        + int(found.fields.get("components_baselined", 0)),
        "growth": int(found.fields.get("unbaselined", 0))
        + int(found.fields.get("dupes_unbaselined", 0))
        + int(found.fields.get("components_unbaselined", 0)),
        "stale": int(found.fields.get("stale", 0))
        + int(found.fields.get("dupes_stale", 0))
        + int(found.fields.get("components_stale", 0)),
    }
    if "unjudged" in found.fields:
        return "unjudged", counts
    if "error" in found.fields:
        return "defect", counts
    if "baselined" not in found.fields:
        return "unjudged", counts
    if counts["growth"]:
        return "raise", counts
    if counts["stale"]:
        return "bankable", counts
    return "current", counts


def standing_members(root: Path) -> list[tuple[str, str]]:
    """The (check, baseline) pairs whose baseline file stands."""
    return [
        (check, rel)
        for check, rel in MEMBERS
        if (root / rel).is_file() or baselinerecords.records_stand(root, rel)
    ]
