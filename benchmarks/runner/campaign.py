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

Usage:
  campaign.py derive --staged-root DIR --campaign FILE \
      [--note <arm>/<prompt>/run-<N>=TEXT]... [--notes FILE] \
      [--verdict <arm>/<prompt>/run-<N>=yes|no]... \
      [--record] [--rows FILE] [--out FILE]
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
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
import token_usage

ARMS = recordvalidate.ARMS + recordvalidate.BOOT_ARMS
PROMPTS = recordvalidate.PROMPTS
BATTERIES = recordvalidate.BATTERIES

STATE_NOT_STARTED = "not-started"
STATE_UNFINISHED = "started-unfinished"
STATE_COMPLETE = "complete"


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
                   note: str | None) -> SimpleNamespace:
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
           verdicts: dict, record: bool, rows_path: Path) -> dict:
    """The derivation itself: read the staged root against the
    declaration and compose the campaign-state record. Rows are
    appended (through recordadd) only when `record` is set."""
    subject = declaration["subject"]
    cells = expand_cells(declaration)
    runs_root = staged_root / "runs" / subject
    out_cells, gaps = [], []
    counts = {"complete": 0, "started_unfinished": 0,
              "not_started": 0, "rows_appended": 0}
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
                                  env_facts, sha, note)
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
        "date": declaration.get("date") or date_cls.today().isoformat(),
        "cells": out_cells,
        "gaps": gaps,
        "undeclared": undeclared,
        "other_subjects": other_subjects,
        "counts": {"declared": len(cells), **counts,
                   "gaps": len(gaps)},
    }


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
        declaration = json.loads(
            Path(args.campaign).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return _fail(f"the campaign declaration at {args.campaign} "
                     f"cannot be read ({exc})")
    if not isinstance(declaration, dict):
        return _fail("the campaign declaration is not a JSON object")
    try:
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
    record = derive(staged_root, declaration, notes, verdicts,
                    record=bool(args.record), rows_path=rows_path)
    text = json.dumps(record, indent=2, sort_keys=True) + "\n"
    counts = record["counts"]
    summary = (f"campaign: {record['subject']} at "
               f"{record['gameright_version']} — "
               f"{counts['complete']} complete, "
               f"{counts['started_unfinished']} started-unfinished, "
               f"{counts['not_started']} not started, "
               f"{counts['gaps']} gap(s), "
               f"{counts['rows_appended']} row(s) appended")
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
    p.add_argument("--out", default=None,
                   help="write the campaign-state record here "
                        "instead of stdout")
    p.set_defaults(fn=cmd_derive)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
