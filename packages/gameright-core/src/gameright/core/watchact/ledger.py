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
from .paths import BASELINE_CHECKS, CI_WORKFLOW_RELS, CODE_MAP_REL, LEDGER_REL, REGISTRY_SURFACES, SHOT_ARTIFACT_REL, SHOT_SRC_RELS
from .plan import _refusal_tail


def default_assemble_ledger(checkout, landing_base: str) -> tuple[list[str], str | None]:
    """#760's seam: assemble the growth ledger's records
    over the merged tree, through the prove side's own
    assembly — ``gameright prove baselines
    --assemble-ledger`` naming the merge base the
    landing was taken at, the same CLI dispatch
    default_rederive uses for the baseline saves (core
    never imports prove). Returns (appended, refusal):
    the descriptions of the records the assembly
    appended, and a refusal when the assembly refuses —
    a move whose entry carries no covering record, or
    a standing record the adjudication refuses — which
    the act flags rather than pushing past. A tree
    carrying no ledger assembles nothing, trivially
    ([], None), no dispatch: the mechanism serves
    repos that declare one."""
    root = Path(checkout).expanduser()
    if not (tree_path(root, LEDGER_REL)).is_file():
        return [], None
    cli = platformfact.sibling_program("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    proc = subprocess.run(
        [
            *program, "prove", "baselines",
            "--root", str(root),
            "--assemble-ledger", landing_base,
        ],
        cwd=root, capture_output=True, text=True,
    )
    appended = [
        line.removeprefix("growth ledger: appended ")
        for line in proc.stdout.splitlines()
        if line.startswith("growth ledger: appended ")
    ]
    if proc.returncode != 0 or "RESULT FAIL" in proc.stdout:
        problems = [
            line for line in proc.stdout.splitlines()
            if line.strip()
            and not line.startswith("growth ledger: the assembly")
            and not line.startswith("RESULT")
        ]
        tail = (
            "; ".join(problems)
            if problems
            else _refusal_tail(proc.stdout, proc.stderr)
        )
        return appended, (
            f"the growth ledger assembly at landing refused: {tail}"
        )
    return appended, None


def default_record(repo: str, pr: int, text: str) -> bool:
    """The act's record on the PR: one comment carrying
    the act and its evidence, the way a desk's acts
    stand on the record."""
    proc = subprocess.run(
        ["gh", "pr", "comment", str(pr), "--repo", repo, "--body", text],
        capture_output=True, text=True,
    )
    return proc.returncode == 0
