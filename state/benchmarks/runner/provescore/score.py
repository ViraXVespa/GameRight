from __future__ import annotations
import json
from pathlib import Path
from .prep import _git, _run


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
