from __future__ import annotations
from gameright.core.registry import Arg, Registry, stand_down
from .standup import _cmd


def _register_13(registry: Registry) -> None:
    registry.register(_cmd(
        "livestream",
        "The Author's livestream activation route (GR #3212, design statement 118): the one write face of the livestream periods record — --on opens a period (its row appended, start stamped, this route's name carried on it), --off closes the open one (its end stamped on the same row, never a delete). At most one period stands open: a second --on refuses in plain words at the record's one-open index, and a --off with none open refuses likewise. The serve's live read derives the mode from the record at the asking — mode on while a period stands open, the carried direction the events at or after its start — and no other writer, page control, or serve-side setter stands. The DSN is never printed.",
        "livestream_cmd",
        args=(
            Arg("on", kind="flag", help="Open a livestream period: the activation's opening act."),
            Arg("off", kind="flag", help="Close the open livestream period: its end stamped on its row."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable or a deployment declaring the domain layer. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="write", posture=stand_down(
        "The livestream activation surface", "its periods record"
    ),
    ))

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_13
