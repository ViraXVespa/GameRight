from __future__ import annotations
from gameright.core.registry import Arg, Registry, stand_down, value
from .standup import _cmd


def _register_12(registry: Registry) -> None:
    registry.register(_cmd(
        "author-land",
        "The Author ingress landing act (GR #3039): land one observed interaction of a user's — the Author's own supply — into the domain layer's interactions record (user_interactions) through the write side's gated form: the subject stated as a recorded identity by reference and validated at ingress as a user-kind identity, refused in plain words where it is not (a landing that would mint a worker refuses at the boundary); the surface required; the desk stated or absent where the act stood in none; the act's moment as its source states it; the source stated on the row; the interaction's own identity deduping the write, so a re-landing writes nothing. No content lands — the act's metadata alone; the interaction's body stays in its own record. With no --source-ref named, the command reads the subject's presence standing back instead: the derivation over the interactions record (standing_user_presence), the latest act per surface and desk with its moment and source, or the named absence where no observation stands. The DSN is never printed.",
        "author_land_cmd",
        args=(
            Arg("subject", help="The subject's recorded identity: its key in the surfaces registry — a user-kind identity, stated by reference. The landing refuses a subject standing under any other kind."),
            Arg("surface", help="The surface the act stood on: its key in the surfaces registry (required for a landing)."),
            Arg("desk", help="The desk the act stood in, where it stood in one; absent, the row states none — absence as data, never a fabricated desk."),
            Arg("acted-at", help="The act's moment as its source states it: an ISO timestamp, zone included."),
            Arg("source", help="The source the observation came through: which driver and store (the row's provenance)."),
            Arg("source-ref", help="The interaction's own identity as its source states it — the dedupe key, scoped by source. Without it, the command reads the subject's presence standing back and lands nothing."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access=lambda a: value(a, "source_ref") != "", posture=stand_down(
        "The Author ingress landing surface", "its interaction landings",
        specimens=({"source_ref": "specimen"}, {})),
    ))


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_12
