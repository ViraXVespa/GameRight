from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path
from .. import (
    changelog,
    changelogland,
    changelogpool,
    generate,
    platformfact,
    watch,
    watchverdict,
)
from ..doclayout import tree_path
from .paths import BASELINE_CHECKS, CI_WORKFLOW_RELS, CODE_MAP_REL, CODE_MAP_ROWS_REL, LEDGER_REL, REGISTRY_SURFACES, SHOT_ARTIFACT_REL, SHOT_SRC_RELS
from .plan import _refusal_tail


REDERIVE_CARRY_REASON = (
    "carried at landing to the weekly consolidation "
    "act: growth beyond the landing's recorded "
    "claims, recorded by the reconcile act — the "
    "weekly act judges the growth"
)


def default_rederive(checkout, landing_with: str | None = None,
                     carry_pair: tuple[str, str] | None = None
                     ) -> tuple[list[str], list[str], str | None]:
    """#661's seam, re-pointed at the landed landing
    derivation: run each baseline's owning check's own
    save over the merged tree, with ``--landing-with``
    naming the incoming side of the merge (the base
    ref the act merged in), so the recomputation is
    judged against the union of the two landings'
    recorded claims — a sibling landing that moved the
    same baseline is an ordinary event, not a refusal.
    Under ``carry_pair`` (GR #2967, the composition's
    landed form in GR #2932 carried to this path) the
    saves also carry the act's raise pair — the standing
    reason naming the carry to the weekly consolidation
    act, the issue the landing PR itself — so growth
    beyond the recorded claims is written at its
    measured size with the raise recorded on its entry,
    never a refusal. Returns (re-derived, skipped,
    refusal): a save that still refuses — a
    recomputation beyond measured growth, the
    derivation's own defect — comes back as the refusal
    text, and the act flags it rather than pushing past
    it. Without an incoming ref the saves run plain, the
    shape the seam carried before the derivation
    landed."""
    root = Path(checkout).expanduser()
    derived: list[str] = []
    skipped: list[str] = []
    design = tree_path(root, 'design')
    if not design.is_dir():
        return derived, skipped, None
    cli = platformfact.sibling_program("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    # The baselines standing in this tree: the file form's
    # JSONs, and — the records form (issue #1747) — every
    # baseline whose decision records stand under
    # state/baseline-records/, its JSON an unversioned fold
    # that may not stand in the checkout at all. The save
    # for a records baseline appends its records and
    # materializes the fold, the same landing discipline in
    # the form the tree carries.
    standing = {path.name for path in design.glob("*-baseline.json")}
    records_root = tree_path(root, "state") / "baseline-records"
    if records_root.is_dir():
        for folder in records_root.iterdir():
            if folder.is_dir() and any(folder.glob("*.json")):
                standing.add(f"{folder.name}.json")
    for name in sorted(standing):
        path = design / name
        rel = f"design/{name}"
        check = BASELINE_CHECKS.get(name)
        if check is None:
            skipped.append(rel)
            continue
        command = [*program, "prove", check, "--save-baseline", rel]
        if landing_with:
            command += ["--landing-with", landing_with]
        if carry_pair is not None:
            reason, issue = carry_pair
            command += ["--allow-raise", reason,
                        "--raise-issue", issue]
        proc = subprocess.run(
            command,
            cwd=root, capture_output=True, text=True,
        )
        if proc.returncode != 0 or "RESULT FAIL" in proc.stdout:
            tail = _refusal_tail(proc.stdout, proc.stderr)
            return derived, skipped, (
                f"the {check} baseline re-derivation at landing refused: {tail}"
            )
        derived.append(rel)
    return derived, skipped, None


def default_regenerate(checkout) -> tuple[list[str], str | None]:
    """#732's seam: regenerate the registry surfaces over
    the merged tree from the tree's own code, through
    generate.run_tree_generate — the same tree-code
    regeneration the auto-render runs on the landed tree,
    verification included. Returns (regenerated, refusal):
    a regeneration the tree's generator refuses or whose
    verification fails comes back as the refusal text, and
    the act flags the conflict rather than pushing past
    it — a derived conflict the regeneration cannot take
    is a valid issue, named in the flag."""
    ok, lines = generate.run_tree_generate(Path(checkout).expanduser())
    if not ok:
        tail = _refusal_tail("\n".join(lines))
        return [], (
            "the registry regeneration at landing refused: " + tail
        )
    return sorted(REGISTRY_SURFACES), None


def default_verify(checkout) -> tuple[bool, list[str], str | None]:
    """The generated-stale act's final read (issue
    #1846): judge the composed tree with the verify
    read itself — ``gameright setup verify`` over the
    checkout, the same read the generated-surfaces CI
    job runs in its whole-tree form — through the same
    sibling dispatch the other seams use. Returns
    (clean, stale, refusal): the surface keys the read
    names stale, and a refusal when the read itself
    cannot run or fails without naming a surface —
    the act flags either rather than pushing past a
    read it could not take."""
    root = Path(checkout).expanduser()
    cli = platformfact.sibling_program("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    proc = subprocess.run(
        [*program, "setup", "verify", "--root", str(root)],
        cwd=root, capture_output=True, text=True,
    )
    stale: list[str] = []
    for line in proc.stdout.splitlines():
        if line.startswith("stale: the ") and " surface" in line:
            key = line[len("stale: the "):].split(" surface", 1)[0].strip()
            if key and key not in stale:
                stale.append(key)
    if proc.returncode == 0 and "RESULT FAIL" not in proc.stdout:
        return True, [], None
    if stale:
        return False, stale, None
    tail = _refusal_tail(proc.stdout, proc.stderr)
    return False, [], f"the verify read over the composed tree refused: {tail}"




def default_sync_map(checkout) -> tuple[int, str | None]:
    """#734's seam: run the code map's own landing sync
    (``gameright doc code-map sync``) over the merged
    tree, the same dispatch default_rederive uses for
    the baseline saves. Returns (standing, refusal):
    the count of items the sync left standing for a
    decision (named on the act's record), and a refusal
    when the sync itself fails — the act flags it
    rather than pushing past it. A tree with no map
    reconciles trivially: (0, None), no dispatch."""
    root = Path(checkout).expanduser()
    if not (
        (tree_path(root, CODE_MAP_ROWS_REL)).is_file()
        or (tree_path(root, CODE_MAP_REL)).is_file()
    ):
        return 0, None
    cli = platformfact.sibling_program("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    proc = subprocess.run(
        [*program, "doc", "code-map", "sync", "--root", str(root)],
        cwd=root, capture_output=True, text=True,
    )
    if proc.returncode != 0 or "RESULT FAIL" in proc.stdout:
        tail = _refusal_tail(proc.stdout, proc.stderr)
        return 0, f"the code-map sync at landing refused: {tail}"
    standing = 0
    for line in proc.stdout.splitlines():
        if line.startswith("RESULT"):
            for token in line.split():
                if token.startswith("standing="):
                    try:
                        standing = int(token.split("=", 1)[1])
                    except ValueError:
                        standing = 0
    return standing, None




def default_regenerate_workflows(checkout) -> tuple[bool, str | None]:
    """#738's seam: regenerate the generated CI workflows
    over the merged tree, through the tree's OWN setup ci
    generator — the tree-code regeneration the verify
    read's dispatch runs, verification included (the
    standing files read back against a fresh generation).
    The installed gameright that drives the
    act never generates a tree's workflows from the
    landed tree's declarations with its own generator
    where the tree carries the generator's source: the
    workflows are the landed tree's generator's output,
    or they are nothing. Returns (regenerated, refusal):
    a tree carrying no generated workflows regenerates
    nothing, trivially (False, None); a refusal names why
    the merged tree's generator could not settle the
    workflows, and the act flags it rather than pushing past
    it."""
    from .. import cisetup

    root = Path(checkout).expanduser()
    if not any((root / rel).is_file() for rel in sorted(CI_WORKFLOW_RELS)):
        return False, None
    ok, lines = cisetup.run_tree_workflows(root)
    if not ok:
        tail = _refusal_tail("\n".join(lines))
        return False, (
            "the CI workflow regeneration at landing refused: " + tail
        )
    return True, None






def _flag_failure(state, entry, sha, flag, issue, events, now) -> dict:
    """Count a failed reconciliation and fire its flag:
    the flag names the valid issue, and the count is
    what a later trigger reads for the repetition."""
    watchverdict.note_reconcile_failure(state, entry["repo"], int(entry["pr"]), flag, now)
    record = watchverdict.flag_event(state, entry, sha, flag, issue, "reconcile-act", now)
    if record is not None:
        events.append(record)
    return {"acted": False, "reason": "flagged", "flag": flag}
