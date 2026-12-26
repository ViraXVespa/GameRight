"""The read-only posture's classification: every acting surface, wired.

Issue #944 landed the posture — a tree's scenario block may record
``read_only: true``, and the surfaces that build governed by hand
(the claim family, the sweeps, the sorter, the packet, the roadmap)
took their read form or stood down by name inside their handlers.
Every other acting surface had never been asked: on a read-only
tree it wrote anyway, by accident of omission. Issue #1123 is the
classification that closes that: every command in the registry
stands in exactly one of three classes under the posture —

- **read** — the surface never writes; the posture does not touch
  it. This class is *mechanical*: it is exactly the set the MCP
  front door's classification (``mcp.ACCESS``) rules ``"read"``,
  read from that table at run time, never restated here.
- **read-form** — the surface acts, and a read form stands: under
  the posture the read form is what runs, and the run says so on
  its face. A form is reached either by the handler itself (the
  packet forces its own dry run), by the server door (``doc mcp``
  writes nothing itself — its calls re-enter dispatch and are
  governed call by call), or by the dispatch gate forcing the
  stated argument transform below (a writer's ``--dry-run``,
  a saver's cleared save argument, a checker's ``--check``).
- **stand-down** — the surface acts and no read form stands: under
  the posture it stands down by name through
  ``found.read_only_stand_down``, in the posture's standing words.

The acting classes are hand-stated in ``CLASS`` below — the
table names only acting commands; a command absent from it is a
read exactly when ACCESS says so, and *unclassified* otherwise.
Unclassified is the safe direction, as it is for ACCESS: the gate
stands an unclassified surface down, and the completeness read in
``tests/test_readonly.py`` pins the table against the full
registry, so a new built-in command cannot ship unclassified —
the same guard ACCESS carries, in the same shape.

The wiring locus is stated per entry. Most entries are the
gate's: ``judge.dispatch`` — the one handler-invocation layer both
doors pass through — consults ``gate`` below before the handler
runs. Entries marked ``handler`` are the surfaces #944 already
wired (and ``setup starter``, wired by this build): the gate
defers to the handler's own words. The starter's entry carries
its stated form: its ``--classify`` and ``--check`` forms read,
a run naming a posture state is the posture's own change act and
proceeds, and any other lay-down stands down — the lift is the
block edited by hand or the starter run that names it, never a
lay-down that happens to pass.

A gate read-form is judged, not trusted: the gate applies the
stated transform, then re-reads whether the call still
writes (``mcp.command_writes`` over the transformed arguments);
a call the transform cannot bring to a read stands down instead
(a ``shot textsize`` call in its capture form is the standing
specimen). The two classifications agree where they overlap by
construction — reads are ACCESS's own set, and a call ACCESS
rules writing is never let through as a plain read — and the
agreement is pinned as a check in the same test file, over
stated specimen arguments for every argument-decided
command.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import found, scenarioprofile

READ = "read"
READ_FORM = "read-form"
STAND_DOWN = "stand-down"

GATE = "gate"
HANDLER = "handler"
DEFERRED = "deferred"


@dataclass(frozen=True)
class Entry:
    """One acting command's stated form under the posture.

    ``force`` is the read-form transform as (argument, value)
    pairs the gate sets on the parsed arguments — the values are
    the command's own parsed shapes (a flag's ``True``, a cleared
    option's ``None``). ``form`` names the read form for the
    gate's line. ``what`` / ``act`` are the stand-down's surface
    and act names, in ``found.read_only_stand_down``'s grammar.
    """

    kind: str  # READ_FORM | STAND_DOWN
    locus: str  # GATE | HANDLER | DEFERRED
    force: tuple[tuple[str, object], ...] = ()
    form: str = ""
    what: str = ""
    act: str = ""


def _form(force, form: str, what: str = "", act: str = "") -> Entry:
    return Entry(
        READ_FORM, GATE, force=tuple(force), form=form, what=what, act=act
    )


def _down(what: str, act: str) -> Entry:
    return Entry(STAND_DOWN, GATE, what=what, act=act)


def _handler(kind: str) -> Entry:
    return Entry(kind, HANDLER)


_DRY = (("dry_run", True),)
_NO_SAVE = (("save_baseline", None),)
_SAVE_FORM = "the check, without the baseline save"
_DRY_FORM = "a dry run"
_ACTION_DRY_FORM = "a dry run of the named action"

#: The acting commands' stated forms. Reads are not here: they
#: are mcp.ACCESS's "read" set, read mechanically (see the module
#: docstring). Grouped and commented as ACCESS is.
CLASS: dict[str, Entry] = {
    # prove — the baseline savers write only on a save run; the
    # read form is the check itself with the save argument
    # cleared. affected-tests writes only its CI emission.
    "prove affected-tests": _form(
        (("emit_ci", None),), "the judgement, without the CI emission"
    ),
    "prove baselines": _form((("save", False),), "the baselines read, unsaved"),
    "prove docs-size": _form(_NO_SAVE, _SAVE_FORM),
    "prove file-cap": _form(_NO_SAVE, _SAVE_FORM),
    "prove script-cap": _form(_NO_SAVE, _SAVE_FORM),
    "prove warnscan": _form(_NO_SAVE, _SAVE_FORM),
    # lint — the GDScript hygiene writers; each has a read-only
    # mode (a dry run; requal's is its check mode).
    "lint blanks": _form(_DRY, _DRY_FORM),
    "lint move": _form(_DRY, _DRY_FORM),
    "lint requal": _form((("check", True),), "the check mode"),
    "lint split": _form(_DRY, _DRY_FORM),
    "lint pysplit": _form(_DRY, _DRY_FORM),
    # shot — the capture and render writers stand down; the
    # argument-decided commands take their read forms. textsize's
    # transform clears its output image only: a call in its
    # capture form (no --from-dir) still writes after the
    # transform and stands down by the gate's re-judgement.
    "shot campaign": _form(_DRY, _DRY_FORM),
    "shot capture": _down("The shot capture surface", "its captures"),
    "shot crop": _down("The shot crop surface", "its image writes"),
    "shot diff": _form(
        (("out", None),), "the report, without the output image"
    ),
    "shot flow": _down("The shot flow surface", "its flow captures"),
    "shot fullmap": _down("The shot fullmap surface", "its map writes"),
    "shot movie": _form(_DRY, _DRY_FORM),
    "shot protocol-emit": _down(
        "The shot protocol-emit surface", "its protocol writes"
    ),
    "shot review": _down("The shot review surface", "its review writes"),
    "shot show": _down("The shot show surface", "its writes"),
    "shot textsize": _form(
        (("out", None),),
        "the measurement report, without the output image",
        what="The shot textsize surface",
        act="its capture",
    ),
    "shot timeline": _form(_DRY, _DRY_FORM),
    "shot tutorial": _form(
        (("run", False),), "the manifest check, without the capture"
    ),
    "shot zoom": _down("The shot zoom surface", "its image writes"),
    # media — the renders write files; sfx takes its dry run;
    # clip's writing ops and composite's build have no argument
    # transform that reaches a read (composite's --verify names
    # an image the caller supplies — the gate invents no input),
    # so their writing forms stand down.
    "media animatic": _down("The media animatic surface", "its film writes"),
    "media book": _down("The media book surface", "its book writes"),
    "media capture-review-media": _down(
        "The capture-review-media surface", "its capture writes"
    ),
    "media clip": _down("The media clip surface", "its clip writes"),
    "media composite": _down(
        "The media composite surface", "its composite build"
    ),
    "media frames": _down("The media frames surface", "its frame writes"),
    "media letter": _down("The media letter surface", "its lettering writes"),
    "media seqextract": _down(
        "The media seqextract surface", "its still writes"
    ),
    "media sfx": _form(_DRY, _DRY_FORM),
    # img — key and remap write images; compare writes only its
    # heatmap, so its read form is the report without it.
    "img compare": _form(
        (("heatmap", None),), "the report, without the heatmap"
    ),
    "img key": _down("The img key surface", "its image writes"),
    "img keytest": _form((( "make_truth", False),), "the golden-set check, truths kept"),
    "shot bake": _form((( "list", True),), "the step listing, nothing run"),
    "prove unused": _form((( "plan_out", None),), "the chunk view, no plan block written"),
    "prove chunk-finish": _form((( "plan_out", None),), "the chunk finish phases, no plan block written"),
    "img remap": _down("The img remap surface", "its image writes"),
    # ship — exports and publishing write; mips reads in its
    # check mode.
    "ship export": _down("The ship export surface", "its export"),
    "ship mips": _form((("check", True),), "the check mode"),
    "ship notes": _down("The ship notes surface", "its notes writes"),
    "ship pages-hash": _form((( "out", None),), "the hash read, no stamp written"),
    "ship postexport": _down(
        "The ship postexport surface", "its post-export acts"
    ),
    # doc — the writers are action-polymorphic and every writer
    # honours --dry-run, so a writing action takes its dry run;
    # the roadmap's wiring stands in its handler (issue #944),
    # including — from this build — its diagnose --fix, which
    # applies the remedies the render performs and so stands
    # down with the acting actions; diagnose without --fix is
    # the handler's read form and proceeds.
    # The MCP server writes nothing itself: it serves, and its
    # calls re-enter dispatch and are governed call by call —
    # its read form is the serving itself, deferred at the gate.
    # mcp-verify launches a server and probes it: no read form
    # stands for the launch, so it stands down. mcp-providers'
    # enumerate writes the declaration file; its list and check
    # actions read and proceed per call.
    "doc changelog": _form(_DRY, _ACTION_DRY_FORM),
    "doc code-map": _form(_DRY, _ACTION_DRY_FORM),
    "doc mcp": Entry(READ_FORM, DEFERRED),
    # A refresh fast-forwards the checkout the serve named. The
    # read form clears that flag and only reads.
    "doc mcp-fresh": _form(
        (("refresh", False),), "the read, without a refresh"
    ),
    "doc mcp-providers": _down(
        "The mcp-providers surface",
        "the enumeration's write into the declaration file",
    ),
    "doc mcp-verify": _down(
        "The mcp-verify surface", "its launched-server probe"
    ),
    "doc new": _form(_DRY, _DRY_FORM),
    "doc patch": _form(_DRY, _DRY_FORM),
    "doc prune": _form((("apply", False),), "the prune listing, unapplied"),
    "doc roadmap": _handler(STAND_DOWN),
    "doc task": _form(_DRY, _ACTION_DRY_FORM),
    "doc tunable": _form(_DRY, _ACTION_DRY_FORM),
    # setup — ci's read form is its drift check, hooks' its
    # hook check, merge-driver's its listing, proof's its
    # unrecorded read. The starter is
    # wired in its handler (see the module docstring): its
    # classify and check forms read, a posture-naming run is
    # the change act, any other lay-down stands down.
    "setup ci": _form((("check", True),), "the drift check"),
    "setup consolidate": _down(
        "The consolidation surface", "its stamps, renders and commit"
    ),
    "setup generate": _down(
        "The pre-PR generation surface", "its pull, remake and staging"
    ),
    "setup hooks": _form((("check", True),), "the hook check"),
    "setup merge-driver": _form((("list", True),), "the driver listing"),
    "setup pretool": _form((("check", True),), "the hook check"),
    "setup proof": _form(
        (("record", False), ("run", False)), "the proof read, unrecorded"
    ),
    "setup starter": _handler(STAND_DOWN),
    # status — the packet takes its read form in its handler
    # (issue #944); the claim family stands down in theirs.
    # populate and bot-status honour --dry-run; friction-scrape
    # writes only its record acts, so its read form is the
    # scrape with them cleared. The file writers and the
    # declared-check executor stand down.
    "status bot-status": _form(_DRY, _DRY_FORM),
    "status claim": _handler(STAND_DOWN),
    "status claims-event": _handler(STAND_DOWN),
    "status claims-sweep": _handler(STAND_DOWN),
    "status friction-scrape": _form(
        (("record", None), ("record_fired", False)),
        "the scrape, without its records",
    ),
    "status generate": _down(
        "The status generate surface", "its report file write"
    ),
    "status issue-event": _handler(STAND_DOWN),
    "status issue-route": _handler(STAND_DOWN),
    "status issue-sort": _handler(STAND_DOWN),
    "status landing-check": _down(
        "The landing-check surface",
        "its execution of the tree's declared checks",
    ),
    "status packet": _handler(READ_FORM),
    "status populate": _form(_DRY, _DRY_FORM),
    "status pr-sweep": _handler(STAND_DOWN),
    "status record-append": _down(
        "The record-append surface", "its append to the record file"
    ),
    "status seat-span": _down(
        "The seat-span surface", "its append to the seat-span store"
    ),
    "status report": _down(
        "The status report surface", "its report generation"
    ),
    # flow — the step executors write their run records and the
    # steps' own acts; no read form stands for an execution.
    "flow gather": _down(
        "The flow gather surface", "its step execution and run record"
    ),
    "flow implement": _down(
        "The flow implement surface", "its step execution"
    ),
    "flow prove": _down(
        "The flow prove surface", "its step execution and verdict records"
    ),
    "flow review": _down(
        "The flow review surface", "its step execution and run record"
    ),
    "flow understand": _down(
        "The flow understand surface", "its step execution"
    ),
    # watch — register, unregister, reconcile, queue and serve
    # write the watch state; label-check and reconcile-act
    # stand down in their handler (issue #944).
    "watch label-check": _handler(STAND_DOWN),
    "watch queue": _down("The watch queue surface", "its watch-state writes"),
    "watch reconcile": _down(
        "The watch reconcile surface", "its watch-state writes"
    ),
    "watch reconcile-act": _handler(STAND_DOWN),
    "watch reconcile-course": _handler(STAND_DOWN),
    "watch register": _down(
        "The watch register surface", "its watch registration"
    ),
    "watch serve": _down(
        "The watch serve surface", "its server and watch-state writes"
    ),
    "watch unregister": _down(
        "The watch unregister surface", "its watch-state writes"
    ),
    # sweep — surface is wired in its handler (a dry run runs;
    # the rest stands down). The retire family writes: act and
    # restore move directories, and verify's origin fetch is
    # the write its classification names — its --no-fetch form
    # remains a caller's choice on an acting tree, and the
    # posture takes the named stand-down, as ACCESS takes the
    # same safe direction.
    "sweep retire-act": _down(
        "The retire-act surface", "its moves into the trash store"
    ),
    "sweep retire-restore": _down(
        "The retire-restore surface", "its moves out of the trash store"
    ),
    "sweep retire-verify": _down(
        "The retire-verify surface", "its origin fetch"
    ),
    "sweep surface": _handler(STAND_DOWN),
    # signal — the journal writers stand down; board-reconcile
    # writes only under --apply, so its read form is the
    # reconcile read with the apply cleared; token's issue and
    # revoke write, its list reads and proceeds per call.
    "signal board-reconcile": _form(
        (("apply", False),), "the reconcile read, unapplied"
    ),
    "signal figcheck": _form(
        (("apply", False),), "the figure reconciliation read, unapplied"
    ),
    "signal merge-regen": _form(
        (("apply", False),), "the merge regeneration read, unapplied"
    ),
    "signal adapter": _down(
        "The signal adapter surface", "its journal append and cursor-state writes"
    ),
    "signal capture-review": _down(
        "The signal capture-review surface", "its capture-set writes"
    ),
    "signal emit": _down(
        "The signal emit surface", "its append to the emissions file"
    ),
    "signal populate": _down(
        "The signal populate surface",
        "its corpus pull's writes to the domain tables",
    ),
    "signal privacy": _down(
        "The signal privacy surface", "its marks-file write"
    ),
    "signal publish": _down(
        "The signal publish surface", "its append to the journal"
    ),
    "signal queue-run": _down(
        "The signal queue-run surface", "its runner's admissions and job starts"
    ),
    "signal queue-submit": _down(
        "The signal queue-submit surface", "its job-record and journal writes"
    ),
    "signal relay-answer": _down(
        "The signal relay-answer surface", "its answer write to the entry's row"
    ),
    "signal relay-ask": _down(
        "The signal relay-ask surface",
        "its entry write and its flag writes on the asker's row",
    ),
    "signal serve": _down(
        "The signal serve surface", "its server and journal writes"
    ),
    "signal setup": _down(
        "The signal setup surface", "its deployment lay-down"
    ),
    "signal staffing": _down(
        "The signal staffing surface",
        "its journal append and episode-state writes",
    ),
    "signal token": _down(
        "The signal token surface", "its token issue and revocation"
    ),
    "signal worktrees": _down(
        "The signal worktrees surface", "its pool acts' tree and journal writes"
    ),
    # slice — the worker protocol's writers: open creates a
    # worktree and seeds its card, start and plan write the
    # card, adjust writes the card and its delta log, expand
    # writes the packet. ACCESS rules the standing forms
    # writes outright (plan's and adjust's --dry-run and
    # expand's --check are callers' choices on an acting
    # tree, as sweep retire-verify's --no-fetch is), so no
    # read form stands under the posture and each stands
    # down by name. About reads and stands in ACCESS's read
    # set, not here.
    "slice adjust": _down(
        "The slice adjust surface", "its card and delta-log writes"
    ),
    "slice commit": _down(
        "The slice commit surface", "its git commit writes"
    ),
    "slice py": _down(
        "The staged script runner", "its script runs and cleanup"
    ),
    "slice gather-pick": _down(
        "The gather picker", "its card and delta-log writes"
    ),
    "slice references": _down(
        "The reference grant surface", "its grant and export writes"
    ),
    "slice expand": _down(
        "The slice expand surface", "its packet writes"
    ),
    "slice open": _down(
        "The slice open surface", "its worktree creation and card writes"
    ),
    "slice plan": _down("The slice plan surface", "its card writes"),
    "slice start": _down("The slice start surface", "its card writes"),
}


def _access_rule(command_id: str):
    """The MCP classification's rule for a command id, or None.

    Imported lazily: mcp imports judge, judge imports this
    module — the cycle is broken the way the found module
    breaks its scenarioprofile import.
    """
    from . import mcp

    return mcp.ACCESS.get(command_id)


def classify(command_id: str) -> str | None:
    """A command's class under the posture: READ, READ_FORM or
    STAND_DOWN — or None when it stands unclassified (an acting
    command the table predates; the gate takes the safe side)."""
    entry = CLASS.get(command_id)
    if entry is not None:
        return entry.kind
    if _access_rule(command_id) == "read":
        return READ
    return None


def entry_for(command_id: str) -> Entry | None:
    return CLASS.get(command_id)


def missing_classifications(registry) -> list[str]:
    """The registry's commands no class covers — the
    completeness read's findings. A command is covered when
    the table states it or ACCESS rules it a read."""
    return [
        command.id
        for command in registry.commands()
        if classify(command.id) is None
    ]


def stale_entries(registry) -> list[str]:
    """Table entries naming no command the registry carries —
    the completeness read's other direction."""
    standing = {command.id for command in registry.commands()}
    return [command_id for command_id in CLASS if command_id not in standing]


def call_writes(command, arguments: dict) -> bool:
    """Whether this call writes, by the MCP classification's
    own reading — the agreement's shared half. ``arguments``
    keys are the parsed arguments' own names (dashes as
    underscores), as the MCP predicates read them."""
    from . import mcp

    return mcp.command_writes(command, arguments)


def _arguments(ctx) -> dict:
    return dict(vars(ctx.args))


def _gate_root(ctx) -> Path | None:
    """The tree whose posture governs the call: the call's own
    --root when it names one (the resolution every handler
    shares, found._root's explicit half), else the tree the
    working directory stands in — or None when no tree stands,
    in which case no posture governs and nothing is gated."""
    arg = getattr(ctx.args, "root", None)
    if arg:
        return Path(str(arg)).expanduser().resolve()
    return found._tree_root_from(Path.cwd().resolve())


def gate(command, ctx) -> found.Found | None:
    """The dispatch gate: this call's posture act, or None when
    the handler may run as called.

    A returned Found is the run's whole answer (a stand-down or
    the posture refusal, printed by the caller in the refusal's
    place). A read-form run returns None after printing its
    saying-so line and forcing the form's arguments on ctx.args.
    """
    entry = entry_for(command.id)
    if entry is None and _access_rule(command.id) == "read":
        return None  # a read: the posture does not touch it
    if entry is not None and entry.locus in (HANDLER, DEFERRED):
        return None  # the surface's own wiring speaks
    root = _gate_root(ctx)
    if root is None:
        return None
    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is not None:
        # A block the reader cannot read past refuses with the
        # problem's own words, as the posture's standing
        # helpers answer it (found.py) — the refusal is theirs.
        return found._posture_refusal(problem)
    if not posture.read_only:
        return None
    arguments = _arguments(ctx)
    if entry is not None and not call_writes(command, arguments):
        return None  # this call reads, whatever its surface can do
    if entry is None:
        # Unclassified: treated as acting, the safe direction —
        # ACCESS's own rule for the same case, one door over.
        down = found.read_only_stand_down(
            root, f"The {command.id} surface", "its acts"
        )
        if down is not None:
            down.fields = {**down.fields, "unclassified": True}
        return down
    if entry.kind == STAND_DOWN:
        return found.read_only_stand_down(root, entry.what, entry.act)
    # A read form: force its arguments, say so on the run's
    # face, and re-judge — a call the transform cannot bring
    # to a read stands down instead of writing under a
    # read-form line.
    for name, value in entry.force:
        setattr(ctx.args, name, value)
    if call_writes(command, _arguments(ctx)):
        return found.read_only_stand_down(
            root,
            entry.what or f"The {command.id} surface",
            entry.act or "its acts",
        )
    ctx.out.line(
        f"{command.id}: the read-only posture is on (recorded in "
        f"SETUP_NOTES.md), so this run takes its read form "
        f"({entry.form}) — nothing is written."
    )
    return None
