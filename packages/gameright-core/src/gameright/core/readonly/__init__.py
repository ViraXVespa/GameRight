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

from pathlib import Path

from .. import found, scenarioprofile

from .forms import (
    READ as READ,  # noqa: F401
    READ_FORM as READ_FORM,  # noqa: F401
    STAND_DOWN as STAND_DOWN,  # noqa: F401
    GATE as GATE,  # noqa: F401
    HANDLER as HANDLER,  # noqa: F401
    DEFERRED as DEFERRED,  # noqa: F401
    Entry as Entry,  # noqa: F401
    _form as _form,  # noqa: F401
    _down as _down,  # noqa: F401
    _handler as _handler,  # noqa: F401
    _DRY as _DRY,  # noqa: F401
    _NO_SAVE as _NO_SAVE,  # noqa: F401
    _SAVE_FORM as _SAVE_FORM,  # noqa: F401
    _DRY_FORM as _DRY_FORM,  # noqa: F401
    _ACTION_DRY_FORM as _ACTION_DRY_FORM,  # noqa: F401
)
from .classes_early import EARLY
from .classes_late import LATE

#: The acting commands' stated forms. Reads are not here: they
#: are mcp.ACCESS's "read" set, read mechanically (see the module
#: docstring). Grouped and commented as ACCESS is.
CLASS: dict[str, Entry] = {**EARLY, **LATE}

def _access_rule(command_id: str):
    """The MCP classification's rule for a command id, or None.

    Imported lazily: mcp imports judge, judge imports this
    module — the cycle is broken the way the found module
    breaks its scenarioprofile import.
    """
    from .. import mcp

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
    from .. import mcp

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
