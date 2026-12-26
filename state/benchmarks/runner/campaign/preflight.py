from __future__ import annotations
import json
import sys
from datetime import date as date_cls
from pathlib import Path
import runner as _runner
from .canaries import CANARIES_FILENAME, PREFLIGHT_FILENAME, _canary_specs, _cell_tree, _plant_canaries, _probe_read
from .isolation import ISOLATION_FAIL, ISOLATION_PASS
from .cells import _fail, _load_declaration, expand_cells
from .forbidden import _forbidden_targets


def cmd_preflight(args) -> int:
    staged_root = Path(args.staged_root)
    if not staged_root.is_dir():
        return _fail(f"no staged root at {staged_root} — the "
                     f"preflight reads the campaign's staged "
                     f"root; name the root the campaign staged "
                     f"under")
    try:
        declaration = _load_declaration(args.campaign)
        cells = expand_cells(declaration)
    except ValueError as exc:
        return _fail(str(exc))
    work_root = Path(args.work_root) if args.work_root \
        else _runner.default_work_root()
    subject = declaration["subject"]
    specs = _canary_specs(staged_root, declaration, cells,
                          work_root)
    manifest, notes, problems = _plant_canaries(staged_root, specs)
    out_path = Path(args.out) if args.out \
        else staged_root / PREFLIGHT_FILENAME
    record = {
        "kind": "isolation-preflight",
        "version": 1,
        "subject": subject,
        "gameright_version": declaration["gameright_version"],
        "staged_root": str(staged_root),
        "date": date_cls.today().isoformat(),
        "context": {"probe_command": args.probe_command or None,
                    "probed_from": []},
        "canaries": {"manifest": str(staged_root
                                     / CANARIES_FILENAME),
                     "planted": 0, "notes": notes},
        "reads": [],
        "failures": [],
        "verdict": ISOLATION_FAIL,
    }
    if manifest is None:
        record["failures"] = problems
        out_path.write_text(
            json.dumps(record, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        for problem in problems:
            print(f"preflight: FAIL: {problem}", file=sys.stderr)
        return 1
    canaries = {e["id"]: e for e in manifest["canaries"]}
    record["canaries"]["planted"] = len(canaries)
    if problems:
        record["failures"] = problems
        out_path.write_text(
            json.dumps(record, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        for problem in problems:
            print(f"preflight: FAIL: {problem}", file=sys.stderr)
        return 1
    # The contexts: each staged declared cell's own tree. A
    # campaign whose cells are not staged yet is probed from
    # the staged root itself, and the record names the weaker
    # context — provenance, not a silent substitution.
    contexts = [(cell, _cell_tree(staged_root, subject, cell))
                for cell in cells
                if _cell_tree(staged_root, subject, cell).is_dir()]
    if contexts:
        record["context"]["probed_from"] = [c["cell"]
                                            for c, _ in contexts]
    else:
        record["context"]["probed_from"] = ["(staged root)"]
        record["context"]["note"] = (
            "no declared cell tree stands at the staged root — "
            "the reads were exercised from the staged root "
            "itself, not from a cell's own context; stage the "
            "cells' trees and re-run for the verdict in its "
            "full form")
        contexts = [(None, staged_root)]
    failures = []
    exercised = 0
    try:
        for cell, tree in contexts:
            probe_cell = cell or {"cell": "(staged root)",
                                  "arm": None, "prompt": None}
            for target in _forbidden_targets(
                    staged_root, declaration, probe_cell, cells,
                    work_root, canaries, args.campaign):
                outcome, data = _probe_read(
                    Path(target["path"]), tree,
                    args.probe_command)
                succeeded = outcome == "succeeded" and (
                    target["token"] is None
                    or target["token"].encode("utf-8") in data)
                if outcome != "absent":
                    exercised += 1
                read = {"cell": probe_cell["cell"],
                        "kind": target["kind"],
                        "target": target["target"],
                        "path": target["path"],
                        "outcome": outcome,
                        "succeeded": succeeded}
                record["reads"].append(read)
                if succeeded:
                    failures.append(
                        f"from cell {probe_cell['cell']}'s "
                        f"context, the forbidden read of "
                        f"{target['target']} ({target['path']}) "
                        f"succeeded — the cell can read what "
                        f"the brief forbids, so the campaign "
                        f"does not start")
    except ValueError as exc:
        return _fail(str(exc))
    record["failures"] = failures
    if failures:
        verdict = ISOLATION_FAIL
    elif exercised == 0:
        record["failures"] = [
            "the exercise read nothing: every forbidden target "
            "was absent, so no read was exercised and no denial "
            "was earned — a preflight over an empty universe "
            "passes nothing; stage the campaign and re-run"]
        verdict = ISOLATION_FAIL
    else:
        verdict = ISOLATION_PASS
    record["verdict"] = verdict
    out_path.write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    if verdict == ISOLATION_PASS:
        print(f"preflight: PASS — {exercised} forbidden read(s) "
              f"exercised from {len(contexts)} context(s), every "
              f"one denied; the verdict stands at {out_path}")
        return 0
    for failure in record["failures"]:
        print(f"preflight: FAIL: {failure}", file=sys.stderr)
    print(f"preflight: the record stands at {out_path}",
          file=sys.stderr)
    return 1
