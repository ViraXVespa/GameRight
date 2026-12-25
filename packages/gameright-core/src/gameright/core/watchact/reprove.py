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


def default_reprove(checkout, base_ref: str, failing: list) -> tuple[bool, list[str]]:
    """The stale-course act's re-proof (issue #1929):
    judge the composed tree by the failing checks'
    local forms, through the same sibling dispatch the
    other seams use. Two legs, each scoped to the
    board's failing set:

    - the prove leg: ``gameright prove triage`` over
      the landing range (``base_ref...HEAD``) — the
      standing speciation run the way the failure
      arrived. Its verdict judges: a PASS leaves
      nothing standing; a speciation carrying a real
      defect or an indeterminate entry names the
      course's stop; a staleness species still standing
      after the course's own remedies names it too —
      the hands did not cure what they were served.
    - the tests leg: every board-named failing test
      (carried on the speciation read) re-run by name
      in its suite's directory, its output read by
      the suite runner's own failure-block parser. A
      test that passes on the composed tree had the
      staleness for its ground; one that still fails
      names the stop with its own exception line.

    The ``generated`` check's local form is the verify
    read, which the act runs beside this seam, so it
    is not re-run here. Returns (clean, problems):
    every standing problem, in the lines that named
    it."""
    root = Path(checkout).expanduser()
    problems: list[str] = []
    cli = platformfact.sibling_program("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    tests = [
        test
        for row in failing
        for test in (row.get("tests") or [])
    ]
    prove_leg = any(
        (row.get("name") or "") != watchverdict.GENERATED_CHECK_NAME
        and not (row.get("tests") or [])
        for row in failing
    )
    if prove_leg:
        proc = subprocess.run(
            [*program, "prove", "triage", "--root", str(root),
             "--range", f"{base_ref}...HEAD"],
            cwd=root, capture_output=True, text=True,
        )
        if proc.returncode != 0 or "RESULT FAIL" in proc.stdout:
            entries = [
                line.strip() for line in proc.stdout.splitlines()
                if line.strip().startswith("- check ")
                or line.strip().startswith("- case ")
            ]
            if entries:
                problems.extend(
                    f"the re-proof's triage speciated: {entry}"
                    for entry in entries
                )
            else:
                problems.append(
                    "the re-proof's triage refused: "
                    + _refusal_tail(proc.stdout, proc.stderr)
                )
    for dotted in tests:
        parts = dotted.split(".")
        target = parts[0] + ".py"
        suite_dir = None
        for candidate in sorted(root.glob("packages/*/tests")):
            if (candidate / target).is_file():
                suite_dir = candidate
                break
        if suite_dir is None:
            problems.append(
                f"the re-proof found no suite carrying {target} "
                f"for the board-named failing test {dotted}"
            )
            continue
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", dotted],
            cwd=suite_dir, capture_output=True, text=True,
        )
        if proc.returncode != 0:
            from .. import suiterun

            blocks = suiterun.parse_failure_blocks(
                proc.stdout + proc.stderr
            )
            if blocks:
                problems.extend(
                    f"the board-named failing test still fails on "
                    f"the composed tree: {kind}: {test} — {exc}"
                    for kind, test, exc in blocks
                )
            else:
                problems.append(
                    f"the board-named failing test {dotted} still "
                    "fails on the composed tree: "
                    + _refusal_tail(proc.stdout, proc.stderr)
                )
    return not problems, problems


def default_reemit_shot(checkout) -> tuple[bool, str | None]:
    """#737's seam: re-emit the shot protocol artifact
    over the merged tree, through the tree's OWN
    generator — a subprocess running the checkout's
    protocolgen with the tree's source dirs on
    PYTHONPATH, the invocation CI itself uses. The
    installed gameright that drives the act renders
    only its own protocol, so it must never emit this
    artifact into a tree. The emission runs twice and
    the second must change no byte (the regeneration
    verified idempotent on the landed tree), and the
    tree's own ``--check`` must then read the artifact
    clean — no defects, no notes. Returns (reemitted,
    refusal): a tree carrying no artifact re-emits
    nothing, trivially (False, None); a refusal names
    why the merged tree's generator could not settle
    the artifact, and the act flags it rather than
    pushing past it."""
    root = Path(checkout).expanduser()
    artifact = root / SHOT_ARTIFACT_REL
    if not artifact.is_file():
        return False, None
    env = dict(os.environ)
    pythonpath = [str(root / rel) for rel in SHOT_SRC_RELS]
    if env.get("PYTHONPATH"):
        pythonpath.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(pythonpath)
    module = [sys.executable, "-m", "gameright.godot_shot.protocolgen"]

    def run(*args: str) -> tuple[int, str, str]:
        proc = subprocess.run(
            [*module, *args],
            cwd=root, env=env, capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout, proc.stderr

    def tail(out: str, err: str = "") -> str:
        return _refusal_tail(out, err)

    code, out, err = run("--emit", str(artifact))
    if code != 0:
        return False, (
            "the shot protocol re-emission at landing refused: "
            f"the merged tree's generator failed to emit ({tail(out, err)})"
        )
    first = artifact.read_bytes()
    code, out, err = run("--emit", str(artifact))
    if code != 0:
        return False, (
            "the shot protocol re-emission at landing refused: "
            f"the merged tree's generator failed to re-emit ({tail(out, err)})"
        )
    if artifact.read_bytes() != first:
        return False, (
            "the shot protocol re-emission at landing refused: "
            "the emission is not idempotent over the merged tree — "
            "a second emission changed bytes the first had settled"
        )
    code, out, err = run("--check")
    if code != 0 or "RESULT PASS" not in out or "regeneration note" in out:
        return False, (
            "the shot protocol re-emission at landing refused: "
            "the tree's own check does not read the re-emitted "
            f"artifact clean ({tail(out, err)})"
        )
    return True, None
