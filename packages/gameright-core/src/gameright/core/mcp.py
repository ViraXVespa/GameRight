"""The MCP server: ``gameright doc mcp`` serves the registry over stdio.

GameRight's MCP surface used to be definitions only — ``generate.py``
renders the tool list (``generated/mcp_tools.json``) from the same
registry the CLI is built from, but nothing served it, so no agent
harness could attach. This module is the server: JSON-RPC 2.0 over
standard input/output, one message per line, standard library only.
Standard output carries only the protocol while the server runs;
anything for a person goes to standard error. (One exception, by the
CLI's own contract: when the server is started through the CLI and
stdin reaches EOF, the CLI prints its usual RESULT line after the
session has ended. It is not part of the protocol.)

The tool list is not maintained here: ``tools/list`` answers with
``generate.mcp_tools(registry)`` — the exact dicts the generator
writes to ``generated/mcp_tools.json``. The served shape is the
restored roots×actions format (issue #524): one root tool per phase
group, called with ``op`` naming the command and the command's own
arguments beside it, validated against the command's own generated
schema before dispatch — plus the ``gameright_server`` root, whose
``orient`` op serves the per-op schemas on demand and whose
``server_info`` op names the server, its surface shape, and the
version's distance from origin/main. Dispatch
enters the same handlers the CLI dispatches to, through the CLI's
own parser, so defaults, choices and coercion are the parser's, not
a second implementation, and through the CLI's own handler-invocation
layer (``judge.dispatch``). The result text is the command's contract
output (body + RESULT line), exactly what a CLI caller sees.

Posture, mirroring ``dd mcp``: **read-only by default**. A call whose
command writes refuses plainly in the result; ``--write`` allows the
full set. The registry definitions carry no read/write metadata, so
the classification lives here, in ``ACCESS`` below: one rule per
command id — ``"read"``, ``"write"``, or a predicate over the call's
arguments for the commands whose action/flag arguments decide (a
``doc changelog check`` reads; an ``assemble`` writes). A command with
no rule — a third-party toolset this table predates — is treated as
writing: the safe direction for a read-only default. A test in
``tests/test_mcp.py`` pins the table against the full registry, so a
new built-in command cannot ship unclassified.

Deriving the table from registry metadata was evaluated (issue
#298) and refused. Twenty-six of the eighty-five rules are predicates
over argument *values* — which ``action`` a doc verb is given,
whether a writer's ``--dry-run`` / ``--check`` escape hatch is set —
and a definition declares an argument's shape, never which of its
values write; that is handler semantics the registry does not carry.
A declared access class could not express the predicates, so
derivation would split one classification across two sources and
still leave a hand table behind; and a defaulted metadata field
could pass a new command silently, where the hand table plus the pin
fails loudly. The classification stays hand-kept here (its read-only posture, stated here.), and the
test pin against the full registry is the accepted guard.
"""
from __future__ import annotations

import contextlib
import importlib
import io
import json
import sys
import traceback
import weakref
from pathlib import Path
from typing import TextIO

from . import __version__, contract, generate, judge, mcpdecl, outputstore
from .registry import Command, Context, Registry

PROTOCOL_VERSION = "2024-11-05"

#: The surface shape this server serves, named on the record by
#: ``server_info`` and the initialize instructions (issue #524): the
#: restored roots×actions format. The flat one-tool-per-command list
#: it replaced was shape "flat"; the benchmark probe derives the
#: shape from the catalog it holds rather than trusting this word.
SURFACE = "roots-actions"

INSTRUCTIONS = (
    "This server serves root tools, one per GameRight phase group: "
    "call a root with `op` set to a command name and that command's "
    "arguments beside it. `gameright_server` op `orient` maps the "
    "surface — every root, its ops, and any op's full input schema. "
    "Before any work, call `gameright_server` op `server_info` once "
    "and read freshness: the version and its distance from "
    "origin/main. Do not proceed on a version that read did not return."
)

READ_ONLY_MESSAGE = (
    "read-only: this command writes, and the MCP server was started "
    "without --write. Start `gameright doc mcp --write` to allow write commands."
)


class _ParamsError(ValueError):
    """Arguments that do not fit a tool: answered as JSON-RPC -32602."""


class _UnknownMethod(ValueError):
    """A method the server does not have: -32601, not an argument problem."""


# ---- the read/write classification -----------------------------
#
# One rule per command id: "read" never writes, "write" always does,
# a callable answers whether *this call* writes from its arguments
# (keys as in the tool schema, dashes as underscores) — keying on the
# CLI's own escape hatches: a --dry-run / --check / --list run of a
# writer writes nothing. Hand-kept on purpose: the module docstring
# records the issue #298 evaluation that refused deriving this table
# from the registry; the test pin is the accepted guard.


def _flag(args: dict, name: str) -> bool:
    return bool(args.get(name))


def _value(args: dict, name: str) -> str:
    value = args.get(name)
    return value if isinstance(value, str) else ""


ACCESS: dict[str, object] = {
    # look — the group's purpose is read-only lookups; every command reads.
    "look about": "read",
    "look changed": "read",
    "look context": "read",
    "look facade": "read",
    "look func": "read",
    "look output": "read",
    "look route": "read",
    "look scenes": "read",
    "look scripts": "read",
    "look stat": "read",
    "look summary": "read",
    "look xref": "read",
    # prove — a read-only verification surface (CONVENTIONS.md); the
    # only writers are the baseline savers — warnscan, docs-size,
    # file-cap and script-cap each write only when --save-baseline
    # is given (issue #442), and baselines only when --save is
    # given (issue #725).
    "prove about": "read",
    "prove affected-tests": lambda a: bool(_value(a, "emit_ci")),
    "prove baselines": lambda a: _flag(a, "save"),
    "prove build": "read",
    "prove caption-correspondence": "read",
    "prove cases": "read",
    "prove catalogs": "read",
    "prove classify": "read",  # derives the CI classification; its only writes are the runner's own GitHub output files, never the tree
    "prove contracts": "read",
    "prove coverage": "read",
    "prove deps": "read",
    "prove docs-size": lambda a: bool(_value(a, "save_baseline")),
    "prove dupes": "read",
    "prove extract": "read",
    "prove facade-graph": "read",  # judges facade units; writes nothing
    "prove file-cap": lambda a: bool(_value(a, "save_baseline")),
    "prove floor-check": "read",  # judges declared floors; writes nothing
    "prove format": "read",
    "prove gd-load": "read",
    "prove import": "read",
    "prove release": "read",  # runs on a scratch copy; the caller's tree is never edited
    "prove load-audit": "read",  # audits a session log of reads before its first ask; reads only
    "prove load-graph": "read",
    "prove mcp-parity": "read",  # judges this install's registry and the server over it; writes nothing
    "prove message-scan": "read",
    "prove prove": "read",
    "prove re-gate": "read",
    "prove script-cap": lambda a: bool(_value(a, "save_baseline")),
    "prove selftests": "read",
    "prove smoke": "read",
    "prove style": "read",
    "prove triage": "read",
    "prove unused": lambda a: bool(_value(a, "plan_out")),  # reads unless --plan-out writes the chunk plan block
    "prove chunk-finish": lambda a: bool(_value(a, "plan_out")),  # reads unless --plan-out writes the chunk plan block
    "prove word-ban": "read",  # censuses a tree's hand text against its declared banned classes; reads only
    "prove warnscan": lambda a: bool(_value(a, "save_baseline")),
    # lint — the GDScript hygiene writers; each has a read-only mode.
    "lint about": "read",
    "lint blanks": lambda a: not _flag(a, "dry_run"),
    "lint hostify": "read",  # advisory scan of live .gd; reads only
    "lint move": lambda a: not (_flag(a, "dry_run") or _value(a, "list_cluster")),
    "lint requal": lambda a: not (_flag(a, "check") or _flag(a, "dry_run")),
    "lint split": lambda a: bool(_value(a, "plan"))
    and not (_flag(a, "dry_run") or _flag(a, "list")),
    "lint pysplit": lambda a: bool(_value(a, "plan")) and not _flag(a, "dry_run"),
    # shot — evidence production: captures and staged sheets write;
    # surveys and measurements read, unless they drive a capture.
    "shot about": "read",
    "shot bake": lambda a: not _flag(a, "list"),  # runs bake steps that write their outputs; --list only lists
    "shot bake-check": "read",
    "shot campaign": lambda a: not _flag(a, "dry_run"),
    "shot capture": "write",
    "shot crop": "write",
    "shot diff": lambda a: bool(_value(a, "out")),
    "shot flow": "write",
    "shot flows": "read",
    "shot fullmap": "write",
    "shot gaps": "read",
    "shot inspect": "read",
    "shot movie": lambda a: not (_flag(a, "list") or _flag(a, "dry_run")),
    "shot ocr": "read",
    "shot protocol-emit": "write",
    "shot review": "write",
    "shot show": "write",
    "shot textsize": lambda a: bool(_value(a, "out")) or not _value(a, "from_dir"),
    "shot curve": "read",  # reads a playtest db; reads only
    "shot timeline": lambda a: not (_flag(a, "list") or _flag(a, "dry_run")),
    "shot tutorial": lambda a: _flag(a, "run"),
    "shot zoom": "write",
    # media — clip renders files (its info op only reads); frames
    # writes the stills it samples; sfx renders wavs unless listing,
    # checking or dry-running; the animatic assembler always writes
    # (the film and its timeline manifest); audiocheck only reads
    # (a verifier: it decodes and measures, and writes nothing);
    # composite builds (writes the flat, the final, the masks and
    # the record) unless --verify is given, which only reads.
    # seqextract writes the stills it extracts; joincheck and
    # freezescan only read (verifiers, like audiocheck); the
    # panel-book letterer and composer always write (lettered
    # panels and their manifest; pages, the PDF and the data model);
    # capture-review-media writes its capture set (the page PNGs
    # and the set's manifest).
    "media about": "read",
    "media animatic": "write",
    "media audiocheck": "read",
    "media book": "write",
    "media capture-review-media": "write",
    "media clip": lambda a: _value(a, "op") != "info",
    "media composite": lambda a: not _value(a, "verify"),
    "media frames": "write",
    "media freezescan": "read",
    "media joincheck": "read",
    "media letter": "write",
    "media seqextract": "write",
    "media sfx": lambda a: not (
        _flag(a, "list") or _flag(a, "check") or _flag(a, "dry_run")
    ),
    # img — key/remap write images; compare writes only its heatmap.
    "img about": "read",
    "img compare": lambda a: bool(_value(a, "heatmap")),
    "img info": "read",
    "img key": "write",
    "img keytest": lambda a: _flag(a, "make_truth"),  # reads unless --make-truth rewrites the truths
    "img matte": "read",
    "img remap": "write",
    # ship — exports and publishing write; mips only in its check mode reads.
    "ship about": "read",
    "ship check": "read",
    "ship export": "write",
    "ship mips": lambda a: not _flag(a, "check"),
    "ship notes": "write",
    "ship pages-hash": lambda a: bool(_value(a, "out")),  # reads unless --out writes a stamp
    "ship postexport": "write",
    # doc — the doc writers are action-polymorphic: the read actions
    # (check / next / get / list / show / row) read, the rest write,
    # and every writer honours --dry-run.
    "doc about": "read",
    "doc changelog": lambda a: _value(a, "action") in ("assemble", "land")
    and not _flag(a, "dry_run"),
    "doc code-map": lambda a: _value(a, "action") in ("patch", "sweep", "sync")
    and not _flag(a, "dry_run"),
    "doc drift": "read",
    "doc mcp": "write",  # the server itself; dispatch refuses it outright
    "doc mcp-verify": "write",  # launches a server and probes it; its own probe is read-class
    # mcp-fresh reads the serve. --refresh fast-forwards the checkout
    # the serve named; without that flag the call only reads.
    "doc mcp-fresh": lambda a: _flag(a, "refresh"),
    # mcp-providers: list and check only read (the declarations, the
    # live lists); enumerate writes the record into the declaration
    # file, so it classifies by its action.
    "doc mcp-providers": lambda a: _value(a, "action") == "enumerate",
    "doc new": lambda a: not _flag(a, "dry_run"),
    "doc patch": lambda a: not _flag(a, "dry_run"),
    "doc prune": lambda a: _flag(a, "apply"),
    "doc roadmap": lambda a: _value(a, "action")
    in ("init", "pillar", "milestone", "add", "set", "render")
    or (_value(a, "action") == "sync" and not _flag(a, "dry_run"))
    or (_value(a, "action") == "milestones" and not _flag(a, "dry_run"))
    or (_value(a, "action") == "diagnose" and _flag(a, "fix")),
    "doc routes": "read",
    "doc skills": "read",
    "doc task": lambda a: _value(a, "action") in ("new", "update", "done", "index")
    and not _flag(a, "dry_run"),
    "doc tunable": lambda a: _value(a, "action") in ("set", "add")
    and not _flag(a, "dry_run"),
    # setup — the bootstrap group: `about` reads; `ci` writes the
    # workflow file, except a --check run, which is a pure drift read.
    # `proof` reads the record, except a --record run, which runs the
    # owed checks and rewrites the block, and a --run run, which runs
    # the closing set whole.
    "setup about": "read",
    "setup ci": lambda a: not _flag(a, "check"),
    # `consolidate` aligns the stamps and renders every
    # surface in the tree — every form writes, the
    # uncommitted form included (the stamps and the renders
    # stand in the working tree).
    "setup consolidate": "write",
    # `generate` pulls, remakes the generated surfaces in the
    # tree and stages what they change — every form writes,
    # --no-pull included (the remake and the staging stand).
    "setup generate": "write",
    # `hooks` installs and uninstalls — both write — except
    # a --check run, which only reads the hook back.
    "setup hooks": lambda a: not _flag(a, "check"),
    "setup install-check": "read",  # reads the install back; writes nothing
    # `merge-driver` resolves and installs — both write — except
    # a --list run, which only prints the declarations.
    "setup merge-driver": lambda a: not _flag(a, "list"),
    "setup pretool": lambda a: not _flag(a, "check"),
    "setup proof": lambda a: _flag(a, "record") or _flag(a, "run"),
    "setup starter": lambda a: not _flag(a, "classify"),
    # `verify` is the verify-only read over the generated
    # surfaces: it renders in scratch worktrees it removes and
    # writes nothing to the judged tree.
    "setup verify": "read",
    # status — the packet run reads GitHub and local roadmaps, but
    # writes the packet file and moves the requester's watermarks;
    # a --dry-run run writes nothing. The report run generates a
    # packet, so it writes as the packet does. The active-check
    # and mechanism-check runs read the checkpoint, the boards
    # and the declared substrates and write nothing; the
    # claims-check run reads the boards alone, and writes
    # nothing either. The claim run is the family's acting
    # half: it posts the §3 grammar block and the board's
    # claim label to one issue, so it writes. The gauges-check run reads the boards,
    # the committed badges and the configured checkouts, and
    # writes nothing either. The receipts-check run reads
    # the named boards and the batch it is handed, and
    # writes nothing either. The receipts-draft run reads
    # the named boards — their merged PRs, their linked
    # issues and their heads' check-runs — and prints the
    # batch's skeleton to the caller's output, and
    # writes nothing either. The gates-check run reads
    # the approval-gates registry it is pointed at, and
    # writes nothing either. The figures-check run reads
    # the record files it is handed — the sources and,
    # when named, the claims file — and writes nothing
    # either. The source-check run reads the claims
    # file it is handed and the live sources the
    # claims name — PyPI, RDAP, the GitHub account
    # read, the count's roots, the quotation's source
    # — and writes nothing either. The rows-check run reads
    # the boards and their code-maps, and writes
    # nothing either. The dispatch run renders one
    # entry's brief to the caller's output and writes
    # nothing; the dispatch-check run reads the store,
    # the registry and the cited sources, and writes
    # nothing either. The signal run reads the same
    # registry and prints its verdict or the signal
    # text; printing is not a write to any surface the
    # house keeps, and no watermark moves. The
    # verify-check run reads the named claims sources
    # and the substrates they name, and writes
    # nothing either. The decisions-check run reads
    # the decisions register, the sources its entries
    # cite and the boards its cards name, and writes
    # nothing either. The scripture-check run reads
    # the ruling records and the sources their quoted
    # spans cite, and writes nothing either. The
    # closure-sweep run reads the named issue's board
    # record, its cross-references and every linked
    # item's state, and writes nothing either — the
    # gate is consulted, the close is not performed.
    # The lag-check run reads the
    # surfaces it is named and writes nothing either.
    # The orient run reads the tree's declared sources
    # (its changelog, its landing declaration, its prove
    # records) and writes nothing either — the bundle is
    # served, not stored.
    # The friction-scrape run reads the friction pool
    # and the consumed set and writes nothing; its
    # --record act writes the consumed set and its
    # --record-fired act the append hook's fired set,
    # so it classifies by its arguments, like the
    # packet.
    # The landing-check run is the family's one
    # execution surface: it runs the commands the
    # tree's own declaration names, and a declared
    # check may itself write — so it classifies as
    # writing here, and dispatch refuses it outright
    # below, as it refuses the server itself: executing
    # config-declared commands is a local CLI act, not
    # a call a server caller may make by naming a tree.
    "status about": "read",
    "status active-check": "read",
    "status bullets-gather": "read",
    "status bot-status": lambda a: not _flag(a, "dry_run"),
    "status claims-check": "read",
    "status claim": "write",
    "status claims-sweep": "write",  # acts on the swept repo: comments and the claim label
    "status claims-event": "write",  # the sweep's acts, aimed by one event
    "status issue-sort": "write",  # acts on the sorted repo: comments and the row:/desk: labels
    "status issue-event": "write",  # the sorter's acts, aimed by one event
    "status issue-route": "write",  # posts the /route statement and moves the desk: label
    "status closure-sweep": "read",
    "status decisions-check": "read",
    "status scripture-check": "read",
    "status dispatch": "read",
    "status dispatch-check": "read",
    "status gates-check": "read",
    "status gate-check": "read",
    "status figures-check": "read",
    "status source-check": "read",
    "status lag-check": "read",
    "status landing-check": "write",  # executes declared commands; dispatch refuses it outright
    "status signal": "read",
    "status cluster-report": "read",
    "status gauges-check": "read",
    "status mechanism-check": "read",
    "status receipts-check": "read",
    "status receipts-draft": "read",
    "status rows-check": "read",
    "status orient": "read",
    "status friction-scrape": lambda a: bool(a.get("record")) or _flag(a, "record_fired"),
    "status verify-check": "read",
    "status pr-verify": "read",  # judges saved connector reads; writes nothing
    "status landing-receipt": "read",  # assembles receipts from live gh reads; writes nothing
    "status record-append": "write",  # appends the dated block and maintains the record's index
    "status seat-span": "write",  # appends one seat's phase-span record to the store
    "status seat-table": "read",  # renders the store's records; writes nothing
    "status pr-sweep": "write",  # acts on the swept repo: comments and labels
    "status packet": lambda a: not _flag(a, "dry_run"),
    "status report": "write",
    "status populate": lambda a: not _flag(a, "dry_run"),  # fixes the window: writes the flow files and moves the watermarks
    "status generate": "write",  # writes the composed report file; moves no watermark
    # flow — the declaration reads: flow check reads the tree's
    # design/flow.yaml and renders its coherence verdict, flow
    # steps renders the same read as the pipeline view; neither
    # executes a step and neither writes. flow gather executes
    # the gather step and writes the run record — a write, and
    # MCP refuses it like the other executing surfaces. flow
    # understand and flow implement execute their steps the
    # same way — writes both. flow prove executes the prove
    # step — it runs the tree's cases, writes their verdicts
    # to the ledger and the record — a write the same way.
    # flow review executes the review act and writes the run
    # record — a write the same way.
    "flow about": "read",
    "flow check": "read",
    "flow steps": "read",
    "flow gather": "write",
    "flow understand": "write",
    "flow implement": "write",
    "flow prove": "write",
    "flow review": "write",
    # watch — the PR watcher: list and verdict read (verdict
    # judges a recorded payload over a throwaway state and
    # writes nothing); register and unregister write the
    # watch state; reconcile writes state and sink; serve
    # executes a server and writes both — a write, refused
    # by a read-only server like the other executing
    # surfaces.
    "watch about": "read",
    "watch list": "read",
    "watch verdict": "read",
    "watch register": "write",
    "watch unregister": "write",
    "watch reconcile": "write",
    "watch reconcile-act": "write",
    "watch reconcile-course": "write",
    "watch label-check": "write",
    "watch queue": "write",
    "watch serve": "write",
    # slice — the worker protocol: about reads; open creates
    # a worktree and seeds its card, start and plan write the
    # card, adjust writes the card and its delta log, expand
    # writes the packet when --out names a file and is a
    # write for the same safe-direction reason as sweep
    # surface (its --check mode writes nothing, but the
    # command's standing form writes). All writes.
    "slice about": "read",
    "slice open": "write",
    "slice start": "write",
    "slice plan": "write",
    "slice adjust": "write",
    "slice commit": "write",
    "slice py": "write",
    "slice gather-pick": "write",
    "slice references": "write",
    "slice expand": "write",
    # sweep — the public-surface sweep: about reads; surface
    # edits public surfaces when it applies an excision, so
    # it is a write even though its queue classes are never
    # touched and a --dry-run writes nothing — the safe
    # direction for a read-only default.
    "sweep about": "read",
    "sweep surface": "write",
    # retire-verify reads everything it judges and writes
    # nothing to a candidate's working tree, but its origin
    # ref fetch updates the candidate repo's refs — a write,
    # as with surface; --no-fetch stands the fetch down.
    "sweep retire-verify": "write",
    # retire-act moves directories into the trash store and
    # fetches origin refs like the verifier; retire-restore
    # moves a directory back out of the store. Both write.
    "sweep retire-act": "write",
    "sweep retire-restore": "write",
    # The expectation checks (issue #1044) fetch the
    # surfaces the caller names and report; they edit
    # nothing and write nothing — reads.
    "sweep read-back": "read",
    "sweep stale": "read",
    # signal — the movement-signaling module: the reads (about,
    # tail, census, metrics, handover, gh-access) resolve live or read the
    # journal and write nothing; setup lays down a deployment,
    # publish appends to a journal (or posts to an endpoint),
    # emit appends one record to an emissions file,
    # serve executes the intake server, staffing persists its
    # episode state on every evaluation and appends its firing
    # to the journal, board-reconcile reads the boards and
    # writes only under --apply (the discharged labels and the
    # face records), merge-regen reads the journal and writes
    # only under --apply (the outcome events, and the render
    # commits it pushes to the target branches), and token
    # writes when it issues or revokes — list only reads.
    "signal about": "read",
    # adapter appends its cycle's events to the journal and
    # persists its cursor state beside it.
    "signal adapter": "write",
    "signal board-reconcile": lambda a: _flag(a, "apply"),
    # capture-review writes its capture set (the view
    # PNGs and the set's manifest).
    "signal capture-review": "write",
    "signal census": "read",
    "signal figcheck": lambda a: _flag(a, "apply"),
    "signal gh-access": "read",
    "signal gpu-account": "read",
    "signal queue-monitor": "read",
    "signal queue-resources": "read",
    "signal queue-status": "read",
    "signal queue-wait": "read",
    # queue-run admits and starts jobs; queue-submit writes
    # the job's record and journals its lifecycle.
    "signal queue-run": "write",
    "signal queue-submit": "write",
    "signal handover": "read",
    "signal merge-regen": lambda a: _flag(a, "apply"),
    "signal metrics": "read",
    "signal tail": "read",
    # wake-script reads the typed store's desk registry and
    # prints the generated hook; it writes nothing.
    "signal wake-script": "read",
    # worktrees reads on list; its pool acts (prepare,
    # assign, release, cycle) write trees and journal
    # events.
    "signal worktrees": lambda a: _value(a, "action") != "list",
    "signal emit": "write",
    # populate pulls a repo's corpus and lands it in the
    # domain tables; it writes on every act it performs.
    "signal populate": "write",
    # the relay pair writes on every act: the ask writes
    # its entry and the asker's flag before its wait
    # stands, and the answer writes the entry's own row.
    "signal relay-answer": "write",
    "signal relay-ask": "write",
    # the assignment record is a read of the domain
    # tables — the refill outcomes and the shadow
    # record — and writes nothing (issue #1187).
    "signal assignment-record": "read",
    # privacy writes the marks file it derives.
    "signal privacy": "write",
    "signal publish": "write",
    "signal staffing": "write",
    "signal serve": "write",
    "signal setup": "write",
    "signal token": lambda a: _value(a, "action") in ("issue", "revoke"),
}


def command_writes(command: Command, arguments: dict) -> bool:
    """Whether calling ``command`` with ``arguments`` would write.

    Unclassified commands (none among the built-ins — a test pins the
    table to the registry) count as writing: read-only is the default
    posture, so the unknown case takes the safe side.
    """
    rule = ACCESS.get(command.id)
    if rule is None:
        return True
    if callable(rule):
        return bool(rule(arguments))
    return rule == "write"


# ---- argument validation -------------------------------------------------------


def _check_value(schema: dict, value: object, where: str) -> None:
    """Raise _ParamsError when one value does not fit its schema shape."""
    if value is None:
        return  # explicit null means "absent" for an optional argument
    kind = schema.get("type")
    if kind == "string" and not isinstance(value, str):
        raise _ParamsError(f"{where} must be words")
    if kind == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
        raise _ParamsError(f"{where} must be a whole number")
    if kind == "number" and (not isinstance(value, (int, float)) or isinstance(value, bool)):
        raise _ParamsError(f"{where} must be a number")
    if kind == "boolean" and not isinstance(value, bool):
        raise _ParamsError(f"{where} must be yes or no (true or false)")
    if kind == "array":
        if not isinstance(value, list):
            raise _ParamsError(f"{where} must be a list")
        item_schema = schema.get("items") or {}
        for i, item in enumerate(value):
            _check_value(item_schema, item, f"{where}[{i}]")
    if "enum" in schema and value not in schema["enum"]:
        raise _ParamsError(
            f"{where} must be one of {', '.join(str(v) for v in schema['enum'])}"
        )


def _validate(schema: dict, args: object) -> None:
    """Raise _ParamsError when the arguments do not fit the tool's shape."""
    if not isinstance(args, dict):
        raise _ParamsError("arguments must be an object")
    props = schema.get("properties", {})
    for key, value in args.items():
        if key not in props:
            raise _ParamsError(f"no argument {key!r}")
        _check_value(props[key], value, f"arguments.{key}")
    for key in schema.get("required", []):
        if key not in args or args[key] is None:
            raise _ParamsError(f"missing argument {key!r}")


# ---- dispatch: JSON arguments -> the CLI's parser -> the handler ---------------


def _to_argv(command: Command, arguments: dict) -> list[str]:
    """Render JSON arguments as CLI argv for the command's own definition.

    Only keys the schema validated reach here. Rebuilding argv and
    letting the CLI parser parse it keeps defaults, choices and type
    coercion in exactly one place — the parser the CLI itself uses.
    """
    argv = [command.group, command.name]
    for arg in command.args:
        key = arg.name.replace("-", "_")
        if key not in arguments or arguments[key] is None:
            continue
        value = arguments[key]
        if arg.kind == "flag":
            if value:
                argv.append(f"--{arg.name}")
        elif arg.kind == "positional":
            if arg.many:
                argv.extend(str(item) for item in value)
            else:
                argv.append(str(value))
        elif arg.many:
            for item in value:
                argv.extend((f"--{arg.name}", str(item)))
        else:
            argv.extend((f"--{arg.name}", str(value)))
    return argv


# One parser per registry, built on first use: build_parser walks every
# command and argument in the registry, and a server session parses on
# every tools/call, so rebuilding per call taxed each call with the full
# registry walk. The registry is the cache key (weakly held, so a dropped
# registry takes its parser with it); a registry is fully registered
# before it is served, so the cached parser cannot go stale in a session.
_parsers: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def _parser_for(registry: Registry):
    """The registry's CLI parser, built once and reused across calls."""
    parser = _parsers.get(registry)
    if parser is None:
        from . import cli as cli_module

        parser = cli_module.build_parser(registry)
        _parsers[registry] = parser
    return parser


def _parse(registry: Registry, command: Command, arguments: dict):
    """Parse the rendered argv with the CLI's parser; bad usage is -32602."""
    parser = _parser_for(registry)
    argv = _to_argv(command, arguments)
    err = io.StringIO()
    # argparse prints usage to stderr and help to stdout before exiting;
    # both are captured so neither can reach the protocol stream.
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        try:
            return parser.parse_args(argv)
        except SystemExit as exc:
            if exc.code == 0:
                raise _ParamsError("arguments not accepted") from None
            lines = [ln for ln in err.getvalue().splitlines() if ln.strip()]
            detail = lines[-1] if lines else "bad arguments"
            detail = detail.split("error:", 1)[-1].strip()
            raise _ParamsError(f"bad arguments for {command.id}: {detail}") from None


def _resolve_handler(command: Command):
    module_name, _, func_name = command.handler.partition(":")
    module = importlib.import_module(module_name)
    return getattr(module, func_name)


def _dispatch(registry: Registry, command: Command, arguments: dict) -> dict:
    """Run one command through its handler and capture its contract output."""
    parsed = _parse(registry, command, arguments)
    handler = _resolve_handler(command)
    buffer = io.StringIO()

    def body(out: contract.Reporter) -> tuple[str, dict]:
        ctx = Context(command, parsed, out, registry)
        # Through the CLI's own invocation layer (judge.dispatch):
        # the judging-installs gate binds here too (issue #533).
        return judge.dispatch(command, handler, ctx)

    # The reporter writes to the buffer; stray prints land there too,
    # never on the protocol stream. An over-budget body is stored
    # whole in the output store (issue #744), as on the CLI door —
    # before the store, this door truncated the overflow away.
    store = outputstore.OutputStore(outputstore.store_dir(Path.cwd()))
    with contextlib.redirect_stdout(buffer):
        code = contract.run(body, stream=buffer, store=store, label=command.id)
    text = buffer.getvalue()
    result: dict = {"content": [{"type": "text", "text": text}]}
    if code != 0:
        result["isError"] = True
    return result


def _plain(exc: BaseException) -> str:
    """The plain-words message of an error, as the CLI would print it."""
    return str(exc) or exc.__class__.__name__


# ---- the server ------------------------------------------------------------------


def _unproject(command: Command, arguments: dict) -> dict:
    """A root call's arguments under the command's own key names.

    Validation ran against the projected schema (``generate``'s
    ``mcp_argument_key``); the ACCESS predicates and the argv
    rebuild key on the command's own argument names, so a projected
    key (today only ``media clip``'s ``clip_op``) is translated back
    here, before either of them sees the call.
    """
    result = dict(arguments)
    for arg in command.args:
        key = arg.name.replace("-", "_")
        projected = generate.mcp_argument_key(command, arg)
        if projected != key and projected in result:
            result[key] = result.pop(projected)
    return result


class Server:
    """One MCP session: the generated root list, the read-only gate, the protocol."""

    def __init__(self, registry: Registry, write: bool = False) -> None:
        self.registry = registry
        self.write = bool(write)
        # The tool list is rendered once, here: the per-op schemas
        # derive from the same registry rendering, and tools/list
        # answers with the list, instead of re-rendering the
        # registry on every request.
        self._tool_list = generate.mcp_tools(registry)
        self._op_schemas = generate.mcp_op_schemas(registry)
        self._roots: dict[str, str] = {}
        for group, _purpose in registry.groups():
            if registry.commands(group):
                self._roots[generate.root_name(group)] = group

    def _root_names(self) -> list[str]:
        return [t["name"] for t in self._tool_list]

    def _error(self, mid: object, code: int, message: str) -> str:
        return json.dumps(
            {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}
        )

    def _call(self, method: str, params: object) -> object:
        """One request's result (raises _ParamsError for argument problems)."""
        if method == "initialize":
            return {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "gameright", "version": __version__},
                "instructions": INSTRUCTIONS,
            }
        if method == "ping":
            return {}
        if method == "tools/list":
            return {"tools": self._tool_list}
        if method == "tools/call":
            return self._call_tool(params)
        raise _UnknownMethod(f"no such method {method!r}")

    def _call_tool(self, params: object) -> dict:
        if not isinstance(params, dict):
            raise _ParamsError("tools/call needs an object with name and arguments")
        name = params.get("name")
        if not isinstance(name, str):
            raise _ParamsError("tools/call needs a tool name")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            raise _ParamsError("arguments must be an object")
        if name == generate.SERVER_ROOT:
            return self._call_server(arguments)
        group = self._roots.get(name)
        if group is None:
            raise _ParamsError(
                f"no tool {name!r}: this server serves root tools — "
                f"{', '.join(self._root_names())}. Call a root with "
                f"`op` set to a command name; `gameright_server` op "
                f"`orient` maps the surface."
            )
        ops = self._op_schemas[name]
        op = arguments.get("op")
        if op is None:
            raise _ParamsError(
                f"{name} needs an op: one of {', '.join(ops)}"
            )
        if not isinstance(op, str) or op not in ops:
            raise _ParamsError(
                f"the {name} tool has no operation {op!r}; "
                f"its operations are: {', '.join(ops)}"
            )
        command = self.registry.get(group, op)
        rest = {k: v for k, v in arguments.items() if k != "op"}
        _validate(ops[op], rest)
        call_args = _unproject(command, rest)
        if command.id == "doc mcp":
            return {
                "content": [
                    {
                        "type": "text",
                        "text": "gameright doc mcp is the MCP server itself; "
                        "it cannot be called through the server.",
                    }
                ],
                "isError": True,
            }
        if command.id == "status landing-check":
            return {
                "content": [
                    {
                        "type": "text",
                        "text": "gameright status landing-check executes "
                        "the commands a tree's own landing declaration "
                        "names; it is a local CLI surface and cannot be "
                        "called through the server.",
                    }
                ],
                "isError": True,
            }
        # A stated MCP tool (issue #998) carries its access
        # class in its record — the server's own readOnlyHint at
        # enumeration, else write — and that record governs its
        # posture here, as the ACCESS table governs native commands.
        route = mcpdecl.routes_for(self.registry).get(command.id)
        if route is not None:
            writes = route.tool.access == "write"
        else:
            writes = command_writes(command, call_args)
        if not self.write and writes:
            return {
                "content": [
                    {"type": "text", "text": f"{command.id}: {READ_ONLY_MESSAGE}"}
                ],
                "isError": True,
            }
        try:
            return _dispatch(self.registry, command, call_args)
        except _ParamsError:
            raise
        except Exception as exc:  # keep the server alive; traceback to stderr
            traceback.print_exc()
            return {"content": [{"type": "text", "text": _plain(exc)}], "isError": True}

    # ---- the server root: orient and server_info --------------------

    def _call_server(self, arguments: dict) -> dict:
        op = arguments.get("op")
        if op is None:
            raise _ParamsError(
                f"{generate.SERVER_ROOT} needs an op: one of "
                f"{', '.join(generate.SERVER_OPS)}"
            )
        if op not in generate.SERVER_OPS:
            raise _ParamsError(
                f"the {generate.SERVER_ROOT} tool has no operation "
                f"{op!r}; its operations are: "
                f"{', '.join(generate.SERVER_OPS)}"
            )
        rest = {k: v for k, v in arguments.items() if k != "op"}
        if op == "server_info":
            if rest:
                raise _ParamsError("server_info takes no arguments beside op")
            from . import mcpfresh

            text = json.dumps(
                {
                    "name": "gameright",
                    "version": __version__,
                    "surface": SURFACE,
                    "roots": self._root_names(),
                    "freshness": mcpfresh.read_serve(),
                },
                indent=2,
            )
            return {"content": [{"type": "text", "text": text}]}
        for key in rest:
            if key not in ("root", "operation"):
                raise _ParamsError(f"no argument {key!r}")
            if not isinstance(rest[key], str):
                raise _ParamsError(f"arguments.{key} must be words")
        return self._orient(rest.get("root"), rest.get("operation"))

    def _orient(self, root: str | None, operation: str | None) -> dict:
        """The discovery map, composed from the live registry.

        No root: every root with its purpose and op count. A root:
        its ops with their full help. A root and an operation: the
        op's full help and its complete input schema — the per-op
        schemas the flat list used to broadcast, served on demand.
        Rendered from the registry the server dispatches from, so
        the map cannot go stale.
        """
        purposes = dict(self.registry.groups())
        if root is None:
            if operation is not None:
                raise _ParamsError("orient needs a root with an operation")
            lines = [
                "This server serves root tools (roots×actions): call a "
                "root with `op` set to a command name and that "
                "command's arguments beside it.",
                "",
            ]
            for name in self._root_names():
                if name == generate.SERVER_ROOT:
                    lines.append(
                        f"{name} — the server itself: orient (this map) "
                        f"and server_info (version and distance from origin/main)."
                    )
                    continue
                group = self._roots[name]
                lines.append(
                    f"{name} — {purposes[group]} "
                    f"({len(self._op_schemas[name])} ops)"
                )
            return {"content": [{"type": "text", "text": "\n".join(lines)}]}
        if root == generate.SERVER_ROOT:
            if operation is not None and operation not in generate.SERVER_OPS:
                raise _ParamsError(
                    f"the {generate.SERVER_ROOT} tool has no operation "
                    f"{operation!r}; its operations are: "
                    f"{', '.join(generate.SERVER_OPS)}"
                )
            tool = next(
                t for t in self._tool_list if t["name"] == generate.SERVER_ROOT
            )
            return {"content": [{"type": "text", "text": tool["description"]}]}
        group = self._roots.get(root)
        if group is None and root in self._roots.values():
            group = root
            root = generate.root_name(group)
        if group is None:
            raise _ParamsError(
                f"no root {root!r}: the roots are "
                f"{', '.join(self._root_names())}"
            )
        commands = {c.name: c for c in self.registry.commands(group)}
        if operation is None:
            lines = [f"{root} — {purposes[group]}", ""]
            for command in commands.values():
                lines.append(f"- {command.name} — {command.help}")
            return {"content": [{"type": "text", "text": "\n".join(lines)}]}
        command = commands.get(operation)
        if command is None:
            raise _ParamsError(
                f"the {root} tool has no operation {operation!r}; "
                f"its operations are: {', '.join(commands)}"
            )
        text = (
            f"{command.id} — {command.help}\n\n"
            f"Call {root} with `op` set to {operation!r} and these "
            f"arguments beside it:\n\n"
            + json.dumps(self._op_schemas[root][operation], indent=2)
        )
        return {"content": [{"type": "text", "text": text}]}

    def handle(self, line: str) -> str | None:
        """One input line: the response line, or None for a notification."""
        try:
            msg = json.loads(line)
        except ValueError:
            return self._error(None, -32700, "not JSON: send one JSON message per line")
        if not isinstance(msg, dict):
            return self._error(None, -32600, "a message must be an object")
        method = msg.get("method")
        if not isinstance(method, str):
            return self._error(msg.get("id"), -32600, "a message needs a method")
        mid = msg.get("id")
        if mid is None:
            return None  # a notification: no answer
        try:
            result = self._call(method, msg.get("params") or {})
        except _UnknownMethod as exc:
            return self._error(mid, -32601, str(exc))
        except _ParamsError as exc:
            return self._error(mid, -32602, str(exc))
        return json.dumps({"jsonrpc": "2.0", "id": mid, "result": result})


def serve(
    registry: Registry,
    write: bool = False,
    inp: TextIO | None = None,
    out: TextIO | None = None,
) -> int:
    """Run the server on the given streams (standard input/output by default)."""
    server = Server(registry, write=write)
    inp = sys.stdin if inp is None else inp
    out = sys.stdout if out is None else out
    for line in inp:
        if not line.strip():
            continue
        response = server.handle(line)
        if response is not None:
            out.write(response + "\n")
            out.flush()
    return 0


def mcp(ctx: Context) -> tuple[str, dict]:
    """Handler for ``gameright doc mcp``: serve until stdin reaches EOF."""
    write = bool(getattr(ctx.args, "write", False))
    if bool(getattr(ctx.args, "progressive", False)):
        from .progressive.server import serve_progressive

        serve_progressive(ctx.registry)
        return "INFO", {"tools": 3, "progressive": True, "write": False}
    serve(ctx.registry, write=write)
    return "INFO", {"tools": len(ctx.registry.commands()), "write": write}
