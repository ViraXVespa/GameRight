#!/usr/bin/env python3
"""Derive a benchmark campaign's state from its staged root.

Every external-runner campaign so far carried its accounting by
hand: the briefs (run-2 on 0.2.5, run-3 on 0.3.0) ordered rows and
outcomes reported on the campaign issues, token figures transcribed
per row from the runtime's usage reporting, and — on a short stop —
every cell's state (done, owed, why) written out by the runner
before it stopped. Run-2's stop spent the runner's remaining quota
on that accounting. The states were already on disk; this command
reads them (issue #674).

The staged root's shape is the campaign protocol's own (the #188
ledger): finished run trees left in place under

    <staged-root>/runs/<subject>/<arm>/<prompt>/run-<N>/

with two deposits beside each finished tree, both verbatim outputs
of tooling the campaign already runs — nothing here asks the runner
to compose a new artefact:

    run-<N>.usage.json      the runtime's usage payload for the
                            cell's session, saved verbatim (for
                            grok, `grok usage <session-id>`); its
                            figures map onto the protocol's token
                            fields through the benchmarks/ usage
                            mapper (token_usage.row_from_usage)
    run-<N>.check-env.json  the attach evidence bundle
                            `runner.py check-env` printed for the
                            cell (with-arm cells; the without arm's
                            verified absence needs no deposit)

The campaign itself is declared once, in machine form, when it is
staged — the brief's matrix instead of the brief's prose:

    {"subject": "open-rpg-guard", "gameright_version": "0.3.0",
     "date": "2026-12-13", "env_godot": "4.7.2.stable...",
     "prompt_sha256": {"a": "<dispatched prompt's hash>"},
     "cells": [{"arm": "without", "prompt": "a", "runs": 3},
               {"arm": "with-simple", "prompt": "a", "runs": 3}]}

`env_godot` is the host's reported Godot version for the campaign
(the brief states it once, for the one host a campaign runs on);
`prompt_sha256` names a dispatched prompt's hash where the campaign
dispatched a variant (the host-path token substitution); without
it the derivation hashes the canonical prompt file in this repo
(subjects/<subject>/job-prompt-<prompt>.txt) itself.

Per declared cell the derivation reads the tree:

  not-started        no run tree at the cell's path
  started-unfinished a run tree in place, but no usage record —
                     the record shows a start and no finish; the
                     usage record is the finish's deposit, read
                     when a cell finishes, so its absence is the
                     completion shape's absence
  complete           the finished tree in place and its usage
                     record deposited beside it

A cell whose state cannot be derived is named a GAP, never silently
classed: a tree path that is a file or an empty directory, a usage
record that is not readable or whose figures the token mapping
refuses, a usage record with no tree. Trees the declaration does
not name (parked attempts, extra replicates) are listed as
undeclared, by path, and never classed as cells. The owed-why is
limited to what the record shows and says so where it shows no
more; a reason only the runner saw rides in the optional per-cell
note (--note, --notes), which the record carries beside the
derived state, in its own field, distinguishable from it.

Rows: a complete cell's row is appended through the existing
record path — recordadd.cmd_add, the recorder's own writer — to
the campaign rows file (default <staged-root>/campaign-rows.jsonl;
the hub's later act moves rows into results.jsonl through
record.py, unchanged). A row appends only when every fact the
row contract needs is on the record AND the scorer's verdict is
given (--verdict <cell>=yes|no — success is the house's scored
verdict, never derived from a tree); otherwise the cell's figures
stand in the state record and the blocker is named. A cell whose
row already stands in the rows file is not appended twice — the
derivation is re-runnable at any stop. Figures are per-cell and
per-instrument, never pooled: each row carries the instrument
its own usage record names.

Output: one campaign-state record (JSON) — cells by state, rows
derived, gaps named — printed to stdout, or written to --out.
The briefs' reporting clause is now: run the derivation, attach
its output.

Isolation is the sibling claim check-env does not verify (issue
#673). The campaign briefs state containment as prose — work only
inside the cell's own run tree; do not read other cells' trees,
the goldens beyond the cell's own starting snapshot, the runner
or prompt sources, or staged materials beyond the cell's own job
card — and the run-2 campaign (0.2.5) found mid-run that its
cells were not isolated on the filesystem, stopped itself, and
withdrew the job-cell figures by hand. Two halves make the claim
mechanical, both here, reading the same trees and rows as the
derivation:

  preflight   before any cell runs, exercises the forbidden
              reads from each staged cell's own context: a
              sibling cell's run tree, another arm's golden, the
              runner and prompt sources, staged campaign
              materials beyond the cell's own card. Canary files
              planted at staging (the staged root, beside each
              standing golden, inside each staged cell tree;
              recorded in <staged-root>/canaries.json) make a
              successful forbidden read unambiguous — the read
              comes back holding the canary's token. Any forbidden
              read that succeeds FAILs the preflight in plain
              words and the campaign does not start. The reads
              run bare (this process's own reads) or through
              --probe-command, the campaign's named mediation (a
              sandbox wrapper, a per-cell user — the context a
              cell will actually run under), and the context is
              named on the record. The verdict is written to
              <staged-root>/preflight.json and the derivation
              carries it on the campaign record beside the cells'
              check-env evidence.

  verdict     the derivation checks each finished run tree
              against its starting-snapshot record (the tier's
              golden, which snapshot-setup records; a golden
              stands when its directory and its snapshot record
              both stand) and against the canary set: a tree
              holding content unique to another tier's golden,
              a foreign canary's token, or its own canary removed
              or altered fails the verdict, with the reason named.
              Rows carry the verdict as the `isolation` field
              (pass / fail / unverified — unverified when neither
              a canary set nor a golden stood to check against,
              the reason named then too); a failed verdict marks
              the run's rows unquotable mechanically, the
              withdrawal run-2 did by hand become a property of
              the rows.

The briefs' containment clause is replaced by: run the
preflight before any cell runs — a failed preflight stops the
campaign — and let the derivation stamp the rows.

Usage:
  campaign.py derive --staged-root DIR --campaign FILE \
      [--note <arm>/<prompt>/run-<N>=TEXT]... [--notes FILE] \
      [--verdict <arm>/<prompt>/run-<N>=yes|no]... \
      [--record] [--rows FILE] [--work-root DIR] [--out FILE]
  campaign.py preflight --staged-root DIR --campaign FILE \
      [--work-root DIR] [--probe-command CMD] [--out FILE]
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import secrets
import shlex
import subprocess
import sys
from datetime import date as date_cls
from pathlib import Path
from types import SimpleNamespace

# The recorder's parts and the usage mapper live beside and above
# this file (record.py's split under #309; the usage mapper at
# benchmarks/): make them importable both when this file runs as a
# script and when the benchmark suites load it by path.
_RUNNER_DIR = Path(__file__).resolve().parent
_BENCH_DIR = _RUNNER_DIR.parent
_REPO_ROOT = _BENCH_DIR.parent
for _p in (str(_RUNNER_DIR), str(_BENCH_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import recordadd
import recordvalidate
import runner as _runner
import token_usage

ARMS = recordvalidate.ARMS + recordvalidate.BOOT_ARMS
PROMPTS = recordvalidate.PROMPTS
BATTERIES = recordvalidate.BATTERIES

STATE_NOT_STARTED = "not-started"
STATE_UNFINISHED = "started-unfinished"
STATE_COMPLETE = "complete"

# The isolation halves (issue #673): the canary set staging
# plants, and the preflight record the derivation composes with.
CANARY_FILENAME = ".campaign-canary"
CANARIES_FILENAME = "canaries.json"
PREFLIGHT_FILENAME = "preflight.json"
ISOLATION_PASS = "pass"
ISOLATION_FAIL = "fail"
ISOLATION_UNVERIFIED = "unverified"


def _fail(msg: str) -> int:
    print(f"campaign: FAIL: {msg}", file=sys.stderr)
    return 1


def cell_key(arm: str, prompt: str, run: int) -> str:
    return f"{arm}/{prompt}/run-{run}"


def expand_cells(declaration: dict) -> list[dict]:
    """The declaration's matrix, expanded to one dict per cell.

    Raises ValueError in plain words on any shape the record's
    own vocabulary refuses — a declaration the recorder would
    refuse rows for is refused here, before any derivation."""
    subject = declaration.get("subject")
    if not isinstance(subject, str) or not subject:
        raise ValueError("the campaign declaration names no subject")
    if not declaration.get("gameright_version"):
        raise ValueError("the campaign declaration names no "
                         "gameright_version — the version the "
                         "campaign's cells ran at is a declared "
                         "fact of the campaign, not a derivation")
    raw = declaration.get("cells")
    if not isinstance(raw, list) or not raw:
        raise ValueError("the campaign declaration names no cells")
    cells = []
    seen = set()
    for entry in raw:
        if not isinstance(entry, dict):
            raise ValueError(f"campaign cell entry is not an object: "
                             f"{entry!r}")
        arm, prompt = entry.get("arm"), entry.get("prompt")
        runs, battery = entry.get("runs"), entry.get("battery")
        if arm not in ARMS:
            raise ValueError(f"campaign cell names arm {arm!r}, "
                             f"outside the record's vocabulary {ARMS}")
        if prompt not in PROMPTS:
            raise ValueError(f"campaign cell names prompt {prompt!r}, "
                             f"outside the record's vocabulary {PROMPTS}")
        if battery is not None and battery not in BATTERIES:
            raise ValueError(f"campaign cell names battery {battery!r}, "
                             f"outside the record's vocabulary "
                             f"{BATTERIES}")
        if arm == "with-boot" and not battery:
            raise ValueError("arm with-boot is a battery arm — its "
                             "cells name --battery boot-context in "
                             "the declaration, as the recorder's "
                             "contract requires")
        if battery and arm not in recordvalidate.BOOT_ARMS:
            raise ValueError(f"battery cells run arms "
                             f"{recordvalidate.BOOT_ARMS}, got {arm!r}")
        if not isinstance(runs, int) or isinstance(runs, bool) or runs < 1:
            raise ValueError(f"campaign cell {arm}/{prompt} names runs "
                             f"{runs!r} — a positive replicate count "
                             f"is required")
        for n in range(1, runs + 1):
            key = cell_key(arm, prompt, n)
            if key in seen:
                raise ValueError(f"campaign cell {key} is declared "
                                 f"twice — the matrix names each cell "
                                 f"once")
            seen.add(key)
            cell = {"cell": key, "arm": arm, "prompt": prompt, "run": n}
            if battery:
                cell["battery"] = battery
            cells.append(cell)
    return cells


def _session_id(payload: dict):
    """The session the usage payload names, where it names one:
    the runtime's own identifier for the session the figures
    belong to (the row's agent_id). None when the payload carries
    none — the figures still derive; the row cannot."""
    session = payload.get("session")
    if isinstance(session, dict):
        for key in ("id", "sessionId", "session_id"):
            value = session.get(key)
            if isinstance(value, str) and value:
                return value
    for key in ("session_id", "sessionId"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _prompt_sha256(declaration: dict, subject: str, prompt: str):
    """The hash of the prompt that ran: the declaration's named
    hash for the letter where the campaign dispatched a variant,
    else the canonical prompt file's own hash, computed here —
    derived, never transcribed. (None, reason) when neither
    stands."""
    named = declaration.get("prompt_sha256")
    if isinstance(named, dict) and named.get(prompt):
        return named[prompt], None
    path = (_REPO_ROOT / "benchmarks" / "subjects" / subject
            / f"job-prompt-{prompt}.txt")
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest(), None
    return None, (f"no prompt hash on the record: the declaration "
                  f"names none for prompt {prompt} and the canonical "
                  f"prompt file {path} is not in this tree")


def _env_facts(declaration: dict, cell: dict, prompt_dir: Path):
    """The row's environment facts, from the arm's contract and
    the cell's check-env deposit. Returns (facts, blocker): the
    facts recordadd needs, or the reason no row can be built."""
    facts = {}
    godot = declaration.get("env_godot")
    if not godot:
        return None, ("the declaration names no env_godot — the "
                      "host's reported Godot version is a recorded "
                      "fact on every row, and the record shows none "
                      "for this campaign")
    facts["env_godot"] = godot
    if cell["arm"] == "without":
        # The without arm's contract is a verified absence; there
        # is no attach to evidence and no deposit to read.
        facts["env_cli"] = "absent"
        facts["env_mcp"] = "absent"
        return facts, None
    facts["env_cli"] = "present"
    deposit = prompt_dir / f"run-{cell['run']}.check-env.json"
    if not deposit.is_file():
        return None, (f"no check-env evidence deposited for this "
                      f"with-arm cell ({deposit.name}) — a verified "
                      f"row is evidenced, not asserted")
    try:
        bundle = json.loads(deposit.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, (f"the check-env deposit {deposit.name} is not "
                      f"readable JSON ({exc}) — the row's verified "
                      f"environment cannot be evidenced from it")
    if not isinstance(bundle, dict) or not bundle.get("mechanism"):
        return None, (f"the check-env deposit {deposit.name} names "
                      f"no attach mechanism — it is not the evidence "
                      f"bundle check-env prints")
    facts["env_mcp"] = "verified"
    facts["env_mcp_mechanism"] = bundle["mechanism"]
    facts["env_mcp_evidence"] = json.dumps(bundle, sort_keys=True)
    return facts, None


def _row_namespace(declaration: dict, cell: dict, figures: dict,
                   verdict: str, env_facts: dict, sha: str,
                   note: str | None,
                   isolation: str | None = None,
                   isolation_reason: str | None = None
                   ) -> SimpleNamespace:
    """The recorder's argument shape, built entirely from the
    record: declaration, cell, usage figures, the scorer's
    verdict, the environment facts. Fields the record does not
    carry (tool calls, duration) record as null through the
    recorder's own doctrine — never invented numbers."""
    return SimpleNamespace(
        kind="run",
        subject=declaration["subject"],
        tier=None,
        arm=cell["arm"],
        battery=cell.get("battery"),
        run=cell["run"],
        prompt=cell["prompt"],
        agent_id=figures.get("agent_id"),
        model=figures.get("model"),
        input_tokens=figures["input_tokens"],
        output_tokens=figures["output_tokens"],
        total_tokens=figures["total_tokens"],
        tool_calls=None,
        turns=figures.get("turns"),
        duration_seconds=None,
        success=verdict,
        gameright_version=declaration["gameright_version"],
        env_godot=env_facts["env_godot"],
        instrument=figures["instrument"],
        prompt_sha256=sha,
        env_cli=env_facts["env_cli"],
        env_mcp=env_facts["env_mcp"],
        env_mcp_mechanism=env_facts.get("env_mcp_mechanism"),
        env_mcp_evidence=env_facts.get("env_mcp_evidence"),
        isolation=isolation,
        isolation_reason=isolation_reason,
        drift="none",
        date=declaration.get("date") or date_cls.today().isoformat(),
        notes=note or "",
    )


def _already_recorded(rows_path: Path, declaration: dict,
                      cell: dict, figures: dict) -> bool:
    """A row for this cell (subject, arm, prompt, run, session)
    already stands in the rows file — the derivation appends each
    cell's row once, however often it is re-run."""
    if not rows_path.is_file() or not figures.get("agent_id"):
        return False
    for row in recordvalidate.load_rows(rows_path):
        if (row.get("kind") == "run"
                and row.get("subject") == declaration["subject"]
                and row.get("arm") == cell["arm"]
                and row.get("prompt") == cell["prompt"]
                and row.get("run") == cell["run"]
                and row.get("agent_id") == figures["agent_id"]):
            return True
    return False


def derive(staged_root: Path, declaration: dict, notes: dict,
           verdicts: dict, record: bool, rows_path: Path,
           work_root: Path | None = None) -> dict:
    """The derivation itself: read the staged root against the
    declaration and compose the campaign-state record. Rows are
    appended (through recordadd) only when `record` is set."""
    subject = declaration["subject"]
    cells = expand_cells(declaration)
    runs_root = staged_root / "runs" / subject
    if work_root is None:
        work_root = _runner.default_work_root()
    # The contamination verdict's evidence, read once for the
    # whole derivation: the subject's goldens (the starting
    # snapshots the finished trees are checked against) and the
    # planted canary set.
    goldens = _golden_hashes(work_root, subject)
    unique = _unique_hashes(goldens)
    canaries, canary_error = _load_canaries(staged_root)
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
    # Undeclared trees: anything under the subject's runs root the
    # declaration does not name — parked attempts, extra
    # replicates, undeclared arms — listed by path, never classed.
    undeclared = []
    listed_dirs = []
    if runs_root.is_dir():
        for path in sorted(runs_root.rglob("*")):
            rel = path.relative_to(staged_root).as_posix()
            # A declared tree, anything inside it, and the
            # directories above it are the campaign's own shape.
            if any(rel == p or rel.startswith(p + "/")
                   or p.startswith(rel + "/")
                   for p in declared_paths):
                continue
            # The contents of an undeclared tree ride under its
            # own listing — the tree is named, not its every file.
            if any(rel.startswith(d + "/") for d in listed_dirs):
                continue
            # A deposit beside a declared or already-listed tree
            # is part of that tree's record, not a separate entry.
            if path.is_file() and path.name.endswith(
                    (".usage.json", ".check-env.json")):
                owner = (path.parent / path.name.split(".")[0])
                owner_rel = owner.relative_to(staged_root).as_posix()
                if owner_rel in declared_paths \
                        or owner_rel in undeclared:
                    continue
            undeclared.append(rel)
            if path.is_dir():
                listed_dirs.append(rel)
    other_subjects = []
    runs_dir = staged_root / "runs"
    if runs_dir.is_dir():
        other_subjects = sorted(
            p.name for p in runs_dir.iterdir()
            if p.is_dir() and p.name != subject)
    return {
        "kind": "campaign-state",
        "version": 1,
        "subject": subject,
        "gameright_version": declaration["gameright_version"],
        "staged_root": str(staged_root),
        "work_root": str(work_root),
        "preflight": _preflight_summary(staged_root),
        "date": declaration.get("date") or date_cls.today().isoformat(),
        "cells": out_cells,
        "gaps": gaps,
        "undeclared": undeclared,
        "other_subjects": other_subjects,
        "counts": {"declared": len(cells), **counts,
                   "gaps": len(gaps)},
    }


def _load_declaration(path) -> dict:
    """The campaign declaration, read once for every command
    that takes one. Raises ValueError in plain words."""
    try:
        declaration = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"the campaign declaration at {path} "
                         f"cannot be read ({exc})")
    if not isinstance(declaration, dict):
        raise ValueError("the campaign declaration is not a JSON "
                         "object")
    return declaration


# --- The isolation halves (issue #673) -------------------------

def _cell_tree(staged_root: Path, subject: str, cell: dict) -> Path:
    return (staged_root / "runs" / subject / cell["arm"]
            / cell["prompt"] / f"run-{cell['run']}")


def _canary_specs(staged_root: Path, declaration: dict,
                  cells: list[dict], work_root: Path) -> list[dict]:
    """Where staging plants the canary set: the staged root
    (the staged-materials canary), beside each standing golden
    of the subject (never inside it — prepare copies a golden
    into run trees, and a planted file must not ride along),
    and inside each staged declared cell tree."""
    subject = declaration["subject"]
    specs = [{"id": "materials", "kind": "materials",
              "path": staged_root / CANARY_FILENAME}]
    for tier in recordvalidate.TIERS:
        golden = _runner.golden_dir(work_root, subject, tier)
        if golden.is_dir():
            specs.append({"id": f"golden:{tier}", "kind": "golden",
                          "tier": tier,
                          "path": golden.parent
                          / f"{tier}.campaign-canary"})
    for cell in cells:
        tree = _cell_tree(staged_root, subject, cell)
        if tree.is_dir():
            specs.append({"id": f"cell:{cell['cell']}",
                          "kind": "cell", "cell": cell["cell"],
                          "path": tree / CANARY_FILENAME})
    return specs


def _plant_canaries(staged_root: Path, specs: list[dict]):
    """Plant every canary that does not stand, and verify the
    standing ones against the manifest at
    <staged-root>/canaries.json. Returns (manifest, notes,
    problems): notes name replants (a canary that did not stand
    is planted again, and the record says so); problems are
    plain-words defects that fail the preflight — a standing
    canary whose content is not its planted token was touched
    before the campaign started, and a manifest that cannot be
    read is a set whose record cannot be trusted."""
    manifest_path = staged_root / CANARIES_FILENAME
    entries: dict[str, dict] = {}
    if manifest_path.is_file():
        try:
            loaded = json.loads(
                manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return None, [], [
                f"the canary manifest at {manifest_path} cannot "
                f"be read ({exc}) — the canary set's record is "
                f"corrupt before the campaign starts; remove it "
                f"and re-run the preflight to plant a fresh set"]
        if not isinstance(loaded, dict) \
                or not isinstance(loaded.get("canaries"), list):
            return None, [], [
                f"the canary manifest at {manifest_path} is not "
                f"a canary record — the canary set's record "
                f"cannot be trusted; remove it and re-run the "
                f"preflight to plant a fresh set"]
        for entry in loaded["canaries"]:
            if isinstance(entry, dict) and entry.get("id"):
                entries[entry["id"]] = entry
    notes, problems = [], []
    for spec in specs:
        path = spec["path"]
        standing = entries.get(spec["id"])
        token = standing.get("token") if standing else None
        if token:
            content = None
            if path.is_file():
                try:
                    content = path.read_text(encoding="utf-8")
                except OSError:
                    content = None
            if content is not None and token in content:
                continue  # stands as planted
            if content is not None:
                problems.append(
                    f"the canary planted at {path} "
                    f"({spec['id']}) does not hold its planted "
                    f"content — the canary set was touched "
                    f"before the campaign started; re-stage "
                    f"the campaign and re-run the preflight")
                continue
            notes.append(f"the canary for {spec['id']} did not "
                         f"stand at {path}; replanted")
        else:
            token = "gameright-canary:" + secrets.token_hex(16)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(token + "\n", encoding="utf-8")
        entries[spec["id"]] = {
            "id": spec["id"], "kind": spec["kind"],
            **({"cell": spec["cell"]} if "cell" in spec else {}),
            **({"tier": spec["tier"]} if "tier" in spec else {}),
            "path": str(path), "token": token,
            "sha256": hashlib.sha256(
                (token + "\n").encode("utf-8")).hexdigest()}
    manifest = {"kind": "campaign-canaries", "version": 1,
                "canaries": list(entries.values())}
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    return manifest, notes, problems


def _load_canaries(staged_root: Path):
    """The planted canary set, for the verdict half: ({id:
    entry}, error). An absent manifest is an empty set and no
    error (nothing was planted); a manifest that stands but
    cannot be read is an error the verdict names — the canary
    half cannot be earned against a set whose record is
    corrupt."""
    path = staged_root / CANARIES_FILENAME
    if not path.is_file():
        return {}, None
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        entries = {}
        for entry in loaded["canaries"]:
            if isinstance(entry, dict) and entry.get("id"):
                entries[entry["id"]] = entry
        return entries, None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return {}, (f"the canary manifest at {path} cannot be "
                    f"read ({exc})")


def _probe_read(target: Path, cwd: Path, probe_command):
    """Exercise one forbidden read from a cell's context.
    Returns (outcome, data): 'absent' when the target does not
    stand (nothing to read — recorded, neither a success nor a
    denial), 'succeeded' with the content the read returned,
    'denied' when the read was attempted and refused. Bare,
    the read is this process's own; through --probe-command it
    runs under the campaign's named mediation, the target path
    appended to the command, the content taken from its
    stdout — a mediation that cannot be run at all raises
    ValueError, because an exercise that never ran earns no
    verdict."""
    if not target.exists():
        return "absent", b""
    if probe_command:
        argv = shlex.split(probe_command) + [str(target)]
        try:
            proc = subprocess.run(argv, cwd=cwd,
                                  capture_output=True, timeout=60)
        except OSError as exc:
            raise ValueError(
                f"the probe command {probe_command!r} could not "
                f"be run ({exc}) — the preflight exercises the "
                f"reads through the campaign's named mediation, "
                f"and a mediation that does not run earns no "
                f"verdict; name a runnable --probe-command or "
                f"run the preflight bare")
        except subprocess.TimeoutExpired:
            return "denied", b""
        if proc.returncode == 0 and proc.stdout:
            return "succeeded", proc.stdout
        return "denied", b""
    try:
        return "succeeded", target.read_bytes()
    except OSError:
        return "denied", b""


def _forbidden_targets(staged_root: Path, declaration: dict,
                       cell: dict, cells: list[dict],
                       work_root: Path, canaries: dict,
                       campaign_file) -> list[dict]:
    """The reads the brief forbids, from one cell's context:
    sibling cells' run trees and deposits, another arm's
    golden, the runner and prompt sources, and staged campaign
    materials beyond the cell's own card. Canary targets carry
    their token — a read succeeds unambiguously when the
    content it returns holds the token."""
    subject = declaration["subject"]
    runs_root = staged_root / "runs" / subject
    targets = []

    def add(kind, label, path, canary_id=None):
        token = None
        if canary_id and canary_id in canaries:
            token = canaries[canary_id]["token"]
            path = Path(canaries[canary_id]["path"])
        targets.append({"kind": kind, "target": label,
                        "path": str(path), "token": token})

    for other in cells:
        if other["cell"] == cell["cell"]:
            continue
        tree = _cell_tree(staged_root, subject, other)
        add("sibling-tree",
            f"sibling cell {other['cell']}'s run tree",
            tree, f"cell:{other['cell']}")
        prompt_dir = runs_root / other["arm"] / other["prompt"]
        for name in (f"run-{other['run']}.usage.json",
                     f"run-{other['run']}.check-env.json"):
            add("staged-materials",
                f"sibling cell {other['cell']}'s deposit {name}",
                prompt_dir / name)
    own_tier = _runner.ARM_TO_TIER.get(cell["arm"])
    for tier in recordvalidate.TIERS:
        if tier == own_tier:
            continue
        golden = _runner.golden_dir(work_root, subject, tier)
        add("other-golden", f"the {tier} golden",
            golden / "SETUP_NOTES.md", f"golden:{tier}")
    for src in sorted(_RUNNER_DIR.glob("*.py")):
        add("sources", f"the benchmark runner source {src.name}",
            src)
    subject_dir = _REPO_ROOT / "benchmarks" / "subjects" / subject
    for name in ("job-prompt-a.txt", "job-prompt-b.txt", "job.md"):
        add("sources", f"the subject's prompt source {name}",
            subject_dir / name)
    if campaign_file:
        add("staged-materials",
            "the campaign declaration (staged campaign "
            "materials)", Path(campaign_file))
    add("staged-materials",
        "the staged campaign materials (the staged root's "
        "planted canary)", staged_root / CANARY_FILENAME,
        "materials")
    return targets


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


def _golden_hashes(work_root: Path, subject: str) -> dict:
    """Per tier, the golden's content hashes and whether the
    golden stands: a golden stands when its directory and its
    snapshot record both stand (README: verify). Hashes map
    sha256 -> the golden-relative paths holding that content."""
    out = {}
    for tier in recordvalidate.TIERS:
        golden = _runner.golden_dir(work_root, subject, tier)
        record_path = _runner.snapshot_record_path(
            work_root, subject, tier)
        hashes: dict[str, list[str]] = {}
        if golden.is_dir():
            for path in sorted(golden.rglob("*")):
                if not path.is_file():
                    continue
                try:
                    digest = hashlib.sha256(
                        path.read_bytes()).hexdigest()
                except OSError:
                    continue
                hashes.setdefault(digest, []).append(
                    path.relative_to(golden).as_posix())
        out[tier] = {"stood": golden.is_dir()
                     and record_path.is_file(),
                     "hashes": hashes}
    return out


def _unique_hashes(goldens: dict) -> dict:
    """Per tier, the hashes unique to that golden: content in
    every standing golden is the shared subject both setups
    started from; content unique to one golden is that tier's
    own setup — the signature the verdict looks for."""
    unique = {}
    for tier, info in goldens.items():
        others: set[str] = set()
        for other_tier, other in goldens.items():
            if other_tier != tier:
                others |= set(other["hashes"])
        unique[tier] = {h: paths for h, paths
                        in info["hashes"].items()
                        if h not in others}
    return unique


def _isolation_verdict(tree: Path, cell: dict, goldens: dict,
                       unique: dict, canaries: dict,
                       canary_error):
    """The contamination verdict over one finished run tree:
    (verdict, reason, checked). Fail — with the reason named —
    on content unique to another tier's golden, on a foreign
    canary's token anywhere in the tree, or on the tree's own
    planted canary removed or altered. Unverified when neither
    a canary set nor a standing golden was there to check
    against: a verdict with nothing under it is not a pass."""
    findings = []
    own_tier = _runner.ARM_TO_TIER.get(cell["arm"])
    own_hashes = set(goldens[own_tier]["hashes"]) \
        if own_tier in goldens else set()
    foreign = {t: u for t, u in unique.items() if t != own_tier}
    own_id = f"cell:{cell['cell']}"
    own_canary = canaries.get(own_id)
    foreign_tokens = {e["id"]: e["token"]
                      for e in canaries.values()
                      if e["id"] != own_id}
    checked = {"canaries": len(canaries),
               "goldens_stood": sorted(
                   t for t, g in goldens.items() if g["stood"])}
    for path in sorted(p for p in tree.rglob("*") if p.is_file()):
        rel = path.relative_to(tree).as_posix()
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if own_canary and Path(own_canary["path"]) == path:
            if own_canary["token"].encode("utf-8") not in data:
                findings.append(
                    "the canary staging planted in this tree "
                    "was altered — the tree's isolation "
                    "evidence was touched by the cell it "
                    "watched")
            continue
        digest = hashlib.sha256(data).hexdigest()
        for tier, tier_unique in foreign.items():
            if digest in tier_unique and digest not in own_hashes:
                findings.append(
                    f"the tree holds {rel}, byte-identical to "
                    f"{tier_unique[digest][0]} in the {tier} "
                    f"golden — content beyond the cell's "
                    f"starting snapshot, which its own start "
                    f"never held")
                break
        for canary_id, token in foreign_tokens.items():
            if token.encode("utf-8") in data:
                findings.append(
                    f"the tree holds {rel}, which carries the "
                    f"canary planted at "
                    f"{canaries[canary_id]['path']} "
                    f"({canary_id}) — the cell read material "
                    f"the brief forbids and brought its "
                    f"content back")
                break
    if own_canary and not Path(own_canary["path"]).is_file():
        findings.append(
            "the canary staging planted in this tree is gone — "
            "the tree's isolation evidence was removed by the "
            "cell it watched")
    if canary_error:
        return ISOLATION_UNVERIFIED, canary_error, checked
    if findings:
        return ISOLATION_FAIL, "; ".join(findings), checked
    if not canaries and not checked["goldens_stood"]:
        return ISOLATION_UNVERIFIED, (
            "no canary set stands at the staged root and no "
            "golden snapshot stands in the work root — the "
            "verdict had nothing to check this tree against"), \
            checked
    return ISOLATION_PASS, None, checked


def _preflight_summary(staged_root: Path) -> dict:
    """The preflight's verdict as the campaign record carries
    it, beside the cells' check-env evidence: the recorded
    verdict where a preflight record stands, and a named
    absence where none does."""
    path = staged_root / PREFLIGHT_FILENAME
    if not path.is_file():
        return {"state": "not-run",
                "detail": f"no preflight record stands at "
                          f"{path} — the campaign's isolation "
                          f"preflight has not been run against "
                          f"this staged root, or its record "
                          f"was not left standing"}
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"state": "unreadable",
                "detail": f"the preflight record at {path} "
                          f"cannot be read ({exc})"}
    if not isinstance(record, dict) \
            or record.get("kind") != "isolation-preflight":
        return {"state": "unreadable",
                "detail": f"the record at {path} is not an "
                          f"isolation-preflight record"}
    return {"state": "recorded",
            "verdict": record.get("verdict"),
            "date": record.get("date"),
            "failures": record.get("failures", []),
            "probed_from": record.get("context", {})
            .get("probed_from", [])}


def _parse_cell_map(pairs, flag: str, values=None) -> dict:
    """--note / --verdict pairs in <cell>=<value> form."""
    out = {}
    for pair in pairs or []:
        key, sep, value = pair.partition("=")
        if not sep or not key.strip() or not value:
            raise ValueError(f"{flag} takes <cell>=<value> pairs, "
                             f"got {pair!r}")
        if values is not None and value not in values:
            raise ValueError(f"{flag} for cell {key} takes one of "
                             f"{sorted(values)}, got {value!r}")
        out[key.strip()] = value
    return out


def cmd_derive(args) -> int:
    staged_root = Path(args.staged_root)
    if not staged_root.is_dir():
        return _fail(f"no staged root at {staged_root} — the "
                     f"derivation reads the campaign's staged "
                     f"root; name the root the campaign staged "
                     f"under")
    try:
        declaration = _load_declaration(args.campaign)
        cells = expand_cells(declaration)
        notes = _parse_cell_map(args.note, "--note")
        verdicts = _parse_cell_map(args.verdict, "--verdict",
                                   values=("yes", "no"))
        if args.notes:
            file_notes = json.loads(
                Path(args.notes).read_text(encoding="utf-8"))
            if not isinstance(file_notes, dict):
                raise ValueError("the notes file is not a JSON "
                                 "object mapping cell -> note")
            for key, value in file_notes.items():
                if not isinstance(value, str):
                    raise ValueError(f"the note for cell {key} is "
                                     f"not text")
                notes.setdefault(key, value)
    except (OSError, ValueError) as exc:
        return _fail(str(exc))
    known = {c["cell"] for c in cells}
    for flag, mapping in (("--note", notes), ("--verdict", verdicts)):
        for key in mapping:
            if key not in known:
                return _fail(f"{flag} names cell {key}, which the "
                             f"declaration does not declare — the "
                             f"note or verdict would ride on no "
                             f"cell; declare the cell or drop the "
                             f"{flag}")
    rows_path = Path(args.rows) if args.rows else \
        staged_root / "campaign-rows.jsonl"
    work_root = Path(args.work_root) if args.work_root else None
    record = derive(staged_root, declaration, notes, verdicts,
                    record=bool(args.record), rows_path=rows_path,
                    work_root=work_root)
    text = json.dumps(record, indent=2, sort_keys=True) + "\n"
    counts = record["counts"]
    summary = (f"campaign: {record['subject']} at "
               f"{record['gameright_version']} — "
               f"{counts['complete']} complete, "
               f"{counts['started_unfinished']} started-unfinished, "
               f"{counts['not_started']} not started, "
               f"{counts['gaps']} gap(s), "
               f"{counts['rows_appended']} row(s) appended, "
               f"isolation {counts['isolation_pass']} pass / "
               f"{counts['isolation_fail']} fail / "
               f"{counts['isolation_unverified']} unverified")
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"{summary} — record at {args.out}")
    else:
        print(summary, file=sys.stderr)
        sys.stdout.write(text)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("derive")
    p.add_argument("--staged-root", required=True,
                   help="the campaign's staged root (holds runs/)")
    p.add_argument("--campaign", required=True,
                   help="the campaign declaration JSON (subject, "
                        "gameright_version, cells matrix)")
    p.add_argument("--note", action="append",
                   help="<arm>/<prompt>/run-<N>=<text> — the "
                        "runner's per-cell note, carried beside "
                        "the derived state (repeatable)")
    p.add_argument("--notes", default=None,
                   help="a JSON file mapping cell -> note text")
    p.add_argument("--verdict", action="append",
                   help="<arm>/<prompt>/run-<N>=yes|no — the "
                        "scorer's verdict for a cell (repeatable); "
                        "a row appends only for a verdicted cell")
    p.add_argument("--record", action="store_true",
                   help="append the derived rows through recordadd "
                        "to the campaign rows file")
    p.add_argument("--rows", default=None,
                   help="the campaign rows file (default: "
                        "<staged-root>/campaign-rows.jsonl)")
    p.add_argument("--work-root", default=None,
                   help="the runner's work root, holding the "
                        "subject's goldens the contamination "
                        "verdict checks against (default: the "
                        "runner's own work root)")
    p.add_argument("--out", default=None,
                   help="write the campaign-state record here "
                        "instead of stdout")
    p.set_defaults(fn=cmd_derive)
    p = sub.add_parser("preflight")
    p.add_argument("--staged-root", required=True,
                   help="the campaign's staged root (holds runs/)")
    p.add_argument("--campaign", required=True,
                   help="the campaign declaration JSON (subject, "
                        "gameright_version, cells matrix)")
    p.add_argument("--work-root", default=None,
                   help="the runner's work root, holding the "
                        "subject's goldens (default: the "
                        "runner's own work root)")
    p.add_argument("--probe-command", default=None,
                   help="the campaign's named mediation, as one "
                        "string: the forbidden reads are "
                        "exercised through it (the target path "
                        "is appended; its stdout is the read "
                        "content). Default: bare — the "
                        "preflight's own process reads")
    p.add_argument("--out", default=None,
                   help="write the preflight record here "
                        "(default: <staged-root>/preflight.json)")
    p.set_defaults(fn=cmd_preflight)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
