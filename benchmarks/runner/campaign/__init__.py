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
import json
from .canaries import (
    CANARIES_FILENAME,  # noqa: F401
    CANARY_FILENAME,  # noqa: F401
    PREFLIGHT_FILENAME,  # noqa: F401
)
from .cells import (
    ARMS,  # noqa: F401
    BATTERIES,  # noqa: F401
    PROMPTS,  # noqa: F401
    STATE_COMPLETE,  # noqa: F401
    STATE_NOT_STARTED,  # noqa: F401
    STATE_UNFINISHED,  # noqa: F401
    cell_key,  # noqa: F401
    expand_cells,  # noqa: F401
)
from .cli import main  # noqa: F401
from .derive import derive  # noqa: F401
from .derivecmd import cmd_derive  # noqa: F401
from .isolation import (
    ISOLATION_FAIL,  # noqa: F401
    ISOLATION_PASS,  # noqa: F401
    ISOLATION_UNVERIFIED,  # noqa: F401
)
from .preflight import cmd_preflight  # noqa: F401
