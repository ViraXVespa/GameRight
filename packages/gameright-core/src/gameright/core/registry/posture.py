"""The posture declarations: what a command definition states
about its own acts, on the definition itself (issue #2237).

A command's classification used to stand in core, keyed by
command id, in hand-kept tables a landing in any package had to
know to visit — the omission debt's mechanism (issues #2048 and
#2197 paid it in one night). The declaration now rides on the
definition, in the defining landing's own module, and both
consumers compose their tables from the definitions at load:

- ``Command.access`` is the MCP door's rule for the command:
  ``"read"``, ``"write"``, or a predicate over the call's
  arguments for the commands whose action/flag arguments decide.
  ``None`` is undeclared, and undeclared counts as writing at
  every door — the safe direction, as the hand table's absence
  did. Issue #298 refused deriving this rule from argument
  *shape*; nothing here derives it. The declaration is the rule
  itself, stated as code beside the arguments it judges, so the
  predicates #298 named stay expressible whole.
- ``Command.posture`` is the read-only posture's Entry for an
  acting command: its stated read form or its stand-down. A
  command with no Entry is a read exactly when its access rule
  says ``"read"`` — the posture's read class is mechanical, read
  from the access declaration, never restated.

This module is a leaf on purpose: every definitions module in
every package already imports the registry, and a declaration
must cost a defining module no new load. The Entry vocabulary
lives here for that reason; ``readonly`` re-exports it under its
own names.
"""
from __future__ import annotations

from dataclasses import dataclass

READ = "read"
READ_FORM = "read-form"
STAND_DOWN = "stand-down"

GATE = "gate"
HANDLER = "handler"
DEFERRED = "deferred"


@dataclass(frozen=True)
class Entry:
    """One acting command's stated form under the read-only posture.

    ``force`` is the read-form transform as (argument, value)
    pairs the gate sets on the parsed arguments — the values are
    the command's own parsed shapes (a flag's ``True``, a cleared
    option's ``None``). ``form`` names the read form for the
    gate's line. ``what`` / ``act`` are the stand-down's surface
    and act names, in ``found.read_only_stand_down``'s grammar.
    ``specimens`` is the gate's stated specimen pair for an
    argument-decided command — one writing call's arguments, one
    reading call's — carried here so the gate's agreement suite
    composes its specimens from the declarations (the census's
    GATE_SPECIMENS fold, issue #2207).
    """

    kind: str  # READ_FORM | STAND_DOWN
    locus: str  # GATE | HANDLER | DEFERRED
    force: tuple[tuple[str, object], ...] = ()
    form: str = ""
    what: str = ""
    act: str = ""
    specimens: tuple[dict, dict] | None = None


def read_form(
    force,
    form: str,
    what: str = "",
    act: str = "",
    specimens: tuple[dict, dict] | None = None,
) -> Entry:
    """A gate read form: the gate forces ``force`` and runs the call."""
    return Entry(
        READ_FORM,
        GATE,
        force=tuple(force),
        form=form,
        what=what,
        act=act,
        specimens=specimens,
    )


def stand_down(
    what: str, act: str, specimens: tuple[dict, dict] | None = None
) -> Entry:
    """A gate stand-down: no read form stands; the posture names it."""
    return Entry(STAND_DOWN, GATE, what=what, act=act, specimens=specimens)


def handler_wired(kind: str) -> Entry:
    """A form the handler itself speaks; the gate defers to its words."""
    return Entry(kind, HANDLER)


#: The shared force tuples and form names the stated forms reuse.
DRY = (("dry_run", True),)
NO_SAVE = (("save_baseline", None),)
SAVE_FORM = "the check, without the baseline save"
DRY_FORM = "a dry run"
ACTION_DRY_FORM = "a dry run of the named action"


def flag(args: dict, name: str) -> bool:
    """An access predicate's flag read: the argument, as a boolean."""
    return bool(args.get(name))


def value(args: dict, name: str) -> str:
    """An access predicate's value read: the argument, as a string."""
    named = args.get(name)
    return named if isinstance(named, str) else ""
