from __future__ import annotations
from gameright.core.registry import Arg, Registry
from .standup import _cmd


def _register_9(registry: Registry) -> None:
    registry.register(_cmd(
        "activity",
        "The surface-activity read (issue #2753): what a surface has done in the layer, route by route — last act, count, and standing silence — from the read layer's derivation (standing_surface_activity), so a surface's footprint is one read's answer instead of a hand census over the layer's tables. With a surface named, its routes stand in a handful of lines (observations, deliveries ack and written read from the layer's records; publish, deliveries read, claims read and the signed /state read read from the serve's access record, issue #2760 — they stood unrecorded until that record landed, and the read's unrecorded form stands for any route the view ever marks so, never stated as a zero). Each surface's block carries its enrolment standing beside the footprint (issue #2851): the derived standing, its moment and its source, from the enrolment record — a cloud surface's store leg stated unobserved, a named silence in the same form. With none named, one summary line per surface; --all carries every surface's route block, and --instances the per-instance rows (a persona's acts under its host) in place of the surface aggregate. The DSN is never printed.",
        "activity_cmd",
        args=(
            Arg("surface", kind="positional", optional=True, help="The surface key (muse, grok-cli, grok-build, grok-bot, or a persona key for its instance rows). Without one, one summary line per surface."),
            Arg("all", kind="flag", help="Every surface's full route block."),
            Arg("instances", kind="flag", help="The per-instance rows in place of the surface aggregate."),
            Arg("dsn", help="The Postgres DSN of the domain layer; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="read",
    ))


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_9
