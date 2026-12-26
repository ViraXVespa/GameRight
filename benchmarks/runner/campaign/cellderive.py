from __future__ import annotations
import contextlib
import io
import json
from pathlib import Path
import recordadd
from . import paths  # noqa: F401  (puts benchmarks/ on the import path)
import token_usage
from .cells import STATE_COMPLETE, STATE_NOT_STARTED, STATE_UNFINISHED
from .rows import _already_recorded, _env_facts, _prompt_sha256, _row_namespace, _session_id
from .isolation import _isolation_verdict


def _derive_cells(cells: list[dict], staged_root: Path, runs_root: Path,
                  declaration: dict, notes: dict, verdicts: dict,
                  record: bool, rows_path: Path, goldens, unique,
                  canaries, canary_error):
    """Derive every declared cell: its state, its figures, its
    contamination verdict and, when `record` is set, its row.
    Returns the cell entries, the gaps, the counts and the
    declared tree paths."""
    subject = declaration["subject"]
    out_cells, gaps = [], []
    counts = {"complete": 0, "started_unfinished": 0,
              "not_started": 0, "rows_appended": 0,
              "isolation_pass": 0, "isolation_fail": 0,
              "isolation_unverified": 0}
    declared_paths = set()
    for cell in cells:
        key = cell["cell"]
        prompt_dir = runs_root / cell["arm"] / cell["prompt"]
        tree = prompt_dir / f"run-{cell['run']}"
        usage_path = prompt_dir / f"run-{cell['run']}.usage.json"
        declared_paths.add(tree.relative_to(staged_root).as_posix())
        entry = {"cell": key, "arm": cell["arm"],
                 "prompt": cell["prompt"], "run": cell["run"]}
        if "battery" in cell:
            entry["battery"] = cell["battery"]
        note = notes.get(key)
        if note is not None:
            entry["note"] = note
        # The malformed shapes are gaps, named before any state
        # is classed: a state derived over a malformed tree would
        # be a smoothing-over, not a derivation.
        if tree.exists() and not tree.is_dir():
            gaps.append({"cell": key, "gap":
                         f"the run-tree path {tree} is a file, not "
                         f"a tree — its state cannot be derived"})
            continue
        if tree.is_dir():
            try:
                has_content = any(tree.iterdir())
            except OSError as exc:
                gaps.append({"cell": key, "gap":
                             f"the run tree at {tree} cannot be "
                             f"read ({exc}) — its state cannot be "
                             f"derived"})
                continue
            if not has_content:
                gaps.append({"cell": key, "gap":
                             f"the run-tree path {tree} holds an "
                             f"empty directory — no tree in it, so "
                             f"no state can be derived from it"})
                continue
        if not tree.is_dir():
            if usage_path.is_file():
                gaps.append({"cell": key, "gap":
                             f"a usage record stands at {usage_path} "
                             f"but no run tree stands at {tree} — "
                             f"figures without the tree they belong "
                             f"to cannot be classed"})
                continue
            entry["state"] = STATE_NOT_STARTED
            entry["owed_why"] = ("no run tree at the cell's path — "
                                 "the record shows no start, and "
                                 "nothing further")
            counts["not_started"] += 1
            out_cells.append(entry)
            continue
        if not usage_path.is_file():
            entry["state"] = STATE_UNFINISHED
            entry["owed_why"] = ("a run tree stands in place but no "
                                 "usage record is deposited beside "
                                 "it — the record shows a start and "
                                 "no finish, and nothing further")
            counts["started_unfinished"] += 1
            out_cells.append(entry)
            continue
        try:
            payload = json.loads(usage_path.read_text(encoding="utf-8"))
            figures = token_usage.row_from_usage(payload)
        except (OSError, ValueError) as exc:
            gaps.append({"cell": key, "gap":
                         f"the usage record at {usage_path} cannot "
                         f"be read into figures ({exc}) — the "
                         f"cell's figures, and so its completion, "
                         f"cannot be derived"})
            continue
        figures["agent_id"] = _session_id(payload)
        entry["state"] = STATE_COMPLETE
        entry["row"] = {k: figures[k] for k in (
            "agent_id", "model", "input_tokens", "output_tokens",
            "total_tokens", "turns", "instrument") if k in figures}
        counts["complete"] += 1
        # The contamination verdict over the finished tree,
        # stamped on the cell and carried onto its row: a
        # failed verdict marks the row unquotable as a
        # property of the row, with the reason named.
        iso_verdict, iso_reason, iso_checked = _isolation_verdict(
            tree, cell, goldens, unique, canaries, canary_error)
        entry["isolation"] = {"verdict": iso_verdict,
                              "checked": iso_checked}
        if iso_reason:
            entry["isolation"]["reason"] = iso_reason
        counts[f"isolation_{iso_verdict}"] += 1
        # The row append: every fact on the record, the scorer's
        # verdict given, and the row not already standing.
        blockers = []
        verdict = verdicts.get(key)
        if verdict is None:
            blockers.append("no scorer's verdict given for this "
                            "cell (--verdict) — success is the "
                            "house's scored verdict, never derived "
                            "from a tree")
        if not figures.get("agent_id"):
            blockers.append("the usage record names no session id "
                            "— a row must name the session it "
                            "measures (agent_id)")
        if not figures.get("model"):
            blockers.append("the usage record names no model — a "
                            "row names the model that ran")
        env_facts, env_blocker = _env_facts(declaration, cell,
                                            prompt_dir)
        if env_blocker:
            blockers.append(env_blocker)
        sha, sha_blocker = _prompt_sha256(declaration, subject,
                                          cell["prompt"])
        if sha_blocker:
            blockers.append(sha_blocker)
        if not blockers and _already_recorded(rows_path, declaration,
                                              cell, figures):
            blockers.append(f"the cell's row already stands in "
                            f"{rows_path} — not appended twice")
        entry["row_appended"] = False
        if blockers:
            entry["row_blocker"] = "; ".join(blockers)
        elif record:
            args = _row_namespace(declaration, cell, figures, verdict,
                                  env_facts, sha, note,
                                  isolation=iso_verdict,
                                  isolation_reason=iso_reason)
            # recordadd prints its own line; the campaign-state
            # record is the output here, so the print is captured
            # and the append stands as the row_appended fact.
            with contextlib.redirect_stdout(io.StringIO()):
                recordadd.cmd_add(args, rows_path)
            entry["row_appended"] = True
            counts["rows_appended"] += 1
        else:
            entry["row_blocker"] = ("not recorded — the derivation "
                                    "was run without --record")
        out_cells.append(entry)
    return out_cells, gaps, counts, declared_paths
