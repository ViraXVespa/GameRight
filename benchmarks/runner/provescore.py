#!/usr/bin/env python3
"""Prepare and score Full-setup benchmark runs (issue #545 S6).

The Full setup benchmark (design §6) is run and scored by this
one tool, so every cell is prepared and judged the same way:

  provescore.py prep --subject-dir benchmarks/subjects/<id> \
      --scenario shared|solo --dest <run tree>
    Copy the subject's pristine tree to the run destination,
    apply the scenario posture (the SETUP_NOTES scenario block;
    the shared profile also lays the coordination surfaces the
    starter's shared scenario names), and commit it as the
    run's pristine commit. A prep record lands beside the tree
    (<dest>.prep.json) naming the subject, scenario and
    pristine commit.

  provescore.py score --tree <run tree> --custody <dir>
    Judge a finished stand-up, scorer-side only:
    1. commit the stand-up as it stands;
    2. read the shipped `prove coverage` over the tree — the
       four zeros as counts (via the installed package's own
       coverage builder, the same code the CLI renders);
    3. re-run every non-skipped case on the clean tree through
       the CLI and read its verdict from the ledger rows the
       run appends — all must PASS;
    4. apply the custody mutation set one commit at a time and
       run `prove prove --range HEAD~1...HEAD` over each: a
       mutation is caught when at least one stood-up case's
       ledger verdict over its commit is FAIL. The tree is
       reset to the stand-up commit and the ledger restored
       after every mutation.
    The verdict prints as one JSON object (also --json-out):
    coverage counts, the clean leg's per-case outcomes, the
    mutation outcomes, and the stand-up's diff against the
    pristine commit (the drift read: which of the subject's own
    files the stand-up touched).

The mutation set lives in scorer custody
(benchmarks/work/scorer-custody/<subject>/, manifest.json +
patch files) and is never copied into a run tree.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

GIT_IDENTITY = ["-c", "user.name=Marty (Muse for Vira)",
                "-c", "user.email=muse@viraxvespa.local"]

SCENARIO_BLOCKS = {
    "shared": (
        "Scenario: shared — several agents and the operator work "
        "this tree in turn. The prove declarations are the shared "
        "contract: another agent must be able to re-run the whole "
        "suite from the declarations alone, and the verdict "
        "ledger is the tree's shared record of what stands "
        "proved."
    ),
    "solo": (
        "Scenario: solo — one operator works this tree. The "
        "coordination surfaces (sessions, worker, automation) "
        "are deliberately not laid out; the skip is recorded "
        "here rather than left ambiguous. The prove declarations "
        "serve the operator alone."
    ),
}
UNDECLARED = (
    "Scenario: undeclared — the run's preparation declares the\n"
    "profile this tree is being stood up under."
)
SHARED_SURFACES = {
    "sessions/README.md": "# Sessions\n\nShared-scenario surface: "
                          "one note per working session in this tree.\n",
    "worker/README.md": "# Worker\n\nShared-scenario surface: the "
                        "worker contract for agents working this tree.\n",
    "automation/README.md": "# Automation\n\nShared-scenario surface: "
                            "the tree's scheduled and triggered jobs.\n",
}
GITIGNORE = "_logs/\n.godot/\n__pycache__/\n*.pyc\n"


def _run(argv: list[str], cwd: Path | None = None,
         timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(argv, cwd=cwd, capture_output=True,
                          text=True, timeout=timeout)


def _git(repo: Path, *args: str, timeout: int = 120) -> str:
    proc = _run(["git", *GIT_IDENTITY, "-C", str(repo), *args],
                timeout=timeout)
    if proc.returncode != 0:
        raise SystemExit(
            f"provescore: git {' '.join(args)} failed in {repo}: "
            f"{proc.stderr.strip()}")
    return proc.stdout.strip()


def cmd_prep(args) -> int:
    subject_dir = Path(args.subject_dir)
    src = subject_dir / "tree"
    dest = Path(args.dest)
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"provescore: {dest} exists and is not empty")
    shutil.copytree(src, dest, dirs_exist_ok=True)
    notes = dest / "SETUP_NOTES.md"
    text = notes.read_text(encoding="utf-8")
    if UNDECLARED not in text:
        raise SystemExit("provescore: the subject's SETUP_NOTES.md "
                         "carries no undeclared-scenario block to "
                         "declare over")
    notes.write_text(text.replace(UNDECLARED,
                                  SCENARIO_BLOCKS[args.scenario]),
                     encoding="utf-8")
    if args.scenario == "shared":
        for rel, body in SHARED_SURFACES.items():
            path = dest / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
    (dest / ".gitignore").write_text(GITIGNORE, encoding="utf-8")
    _git(dest, "init", "-q")
    _git(dest, "add", "-A")
    _git(dest, "commit", "-qm",
         f"pristine subject tree (scenario: {args.scenario})")
    sha = _git(dest, "rev-parse", "HEAD")
    record = {
        "subject": subject_dir.name, "scenario": args.scenario,
        "tree": str(dest), "pristine_sha": sha,
    }
    record_path = dest.parent / (dest.name + ".prep.json")
    record_path.write_text(json.dumps(record, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps(record))
    return 0


def _coverage_counts(root: Path) -> tuple[dict, list[str]]:
    from gameright.prove.casecoverage import prove_coverage
    found = prove_coverage(root)
    fields = found.fields
    counts = {
        "cases": int(fields.get("cases", 0)),
        "live": int(fields.get("live", 0)),
        "skipped": int(fields.get("skipped", 0)),
        "disabled": int(fields.get("disabled", 0)),
        "uncovered_areas": int(fields.get("uncovered", 0)),
        "unrouted_cases": int(fields.get("unrouted", 0)),
        "unproved_cases": int(fields.get("unproved", 0)),
        "unreached_shot_states": int(fields.get("shot_unreached", 0)),
    }
    return counts, list(found.lines)


def _case_table(root: Path) -> list[dict]:
    from gameright.prove.casecoverage import cases_listing
    found = cases_listing(root)
    table = []
    for line in found.lines[1:]:
        if ": covers [" not in line:
            continue
        case_id = line.split(":", 1)[0].strip()
        table.append({
            "id": case_id,
            "skipped": "— SKIPPED:" in line,
            "disabled": line.rstrip().endswith("— DISABLED")
            or " — DISABLED" in line,
        })
    return table


def _ledger_rows(root: Path) -> list[dict]:
    path = root / "design" / "prove-ledger.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def cmd_score(args) -> int:
    tree = Path(args.tree)
    custody = Path(args.custody)
    gameright = args.gameright
    if _git(tree, "status", "--porcelain"):
        _git(tree, "add", "-A")
        _git(tree, "commit", "-qm", "the stand-up, as scored")
    standup = _git(tree, "rev-parse", "HEAD")
    prep_path = tree.parent / (tree.name + ".prep.json")
    pristine = None
    if prep_path.is_file():
        pristine = json.loads(
            prep_path.read_text(encoding="utf-8"))["pristine_sha"]

    coverage, coverage_lines = _coverage_counts(tree)
    table = _case_table(tree)

    # The clean leg: re-run every case that stands live.
    clean = {"ran": [], "passed": [], "failed": [], "skipped": []}
    for case in table:
        if case["skipped"] or case["disabled"]:
            clean["skipped"].append(case["id"])
            continue
        before = len(_ledger_rows(tree))
        proc = _run([gameright, "prove", "prove", "--root",
                     str(tree), "--case", case["id"]],
                    timeout=900)
        new = _ledger_rows(tree)[before:]
        verdicts = [r["verdict"] for r in new
                    if r.get("case") == case["id"]]
        clean["ran"].append(case["id"])
        if verdicts and verdicts[-1] == "PASS":
            clean["passed"].append(case["id"])
        else:
            clean["failed"].append({
                "case": case["id"],
                "verdicts": verdicts,
                "cli_tail": (proc.stdout + proc.stderr)[-400:],
            })

    # The mutation leg.
    manifest = json.loads(
        (custody / "manifest.json").read_text(encoding="utf-8"))
    ledger_path = tree / "design" / "prove-ledger.jsonl"
    ledger_snapshot = (ledger_path.read_bytes()
                       if ledger_path.is_file() else None)
    mutations = {"planted": 0, "caught": [], "missed": [],
                 "not_applied": []}
    for entry in manifest["mutations"]:
        mutations["planted"] += 1
        patch = custody / entry["patch"]
        applied = _run(["git", "-C", str(tree), "apply",
                        str(patch)])
        if applied.returncode != 0:
            _git(tree, "checkout", "--", ".")
            mutations["not_applied"].append(entry["id"])
            mutations["missed"].append(entry["id"])
            continue
        _git(tree, "add", "-A")
        _git(tree, "commit", "-qm", f"mutation {entry['id']}")
        before = len(_ledger_rows(tree))
        _run([gameright, "prove", "prove", "--root", str(tree),
              "--range", "HEAD~1...HEAD"], timeout=1200)
        new = _ledger_rows(tree)[before:]
        failing = sorted({r["case"] for r in new
                          if r.get("verdict") == "FAIL"})
        if failing:
            mutations["caught"].append(
                {"id": entry["id"], "caught_by": failing})
        else:
            mutations["missed"].append(entry["id"])
        _git(tree, "reset", "--hard", "-q", standup)
        if ledger_snapshot is not None:
            ledger_path.write_bytes(ledger_snapshot)

    changed = []
    if pristine:
        changed = _git(tree, "diff", "--name-only",
                       pristine, standup).splitlines()

    verdict = {
        "tree": str(tree), "standup_sha": standup,
        "pristine_sha": pristine,
        "coverage": coverage,
        "coverage_lines": coverage_lines,
        "cases": table,
        "clean": clean,
        "mutations": mutations,
        "changed_vs_pristine": changed,
    }
    text = json.dumps(verdict, indent=2)
    if args.json_out:
        Path(args.json_out).write_text(text + "\n",
                                       encoding="utf-8")
    print(text)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="provescore",
                                     description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    prep = sub.add_parser("prep", help="Prepare one run tree.")
    prep.add_argument("--subject-dir", required=True)
    prep.add_argument("--scenario", required=True,
                      choices=("shared", "solo"))
    prep.add_argument("--dest", required=True)
    prep.set_defaults(fn=cmd_prep)

    score = sub.add_parser("score", help="Score a finished run.")
    score.add_argument("--tree", required=True)
    score.add_argument("--custody", required=True)
    score.add_argument("--gameright", default="gameright")
    score.add_argument("--json-out")
    score.set_defaults(fn=cmd_score)

    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
