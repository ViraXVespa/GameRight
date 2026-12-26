"""The read-only posture's entry forms: the stated read forms and stand-downs an acting command takes."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .. import found, scenarioprofile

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
