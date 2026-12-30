from __future__ import annotations
from gameright.core.registry import Arg, Registry
from .standup import _cmd


def _register_9(registry: Registry) -> None:
    registry.register(_cmd(
        "host-load",
        "Read the host-load series (issue #2788): per working day, the fifteen-minute load's median and p90, the shares of the day over the saturation line (1.5 — this VM's shared CPUs) and inside the crisis band (9.0 — where every crisis spot read the house holds stood), and the standing workers count the same rows carry, so a day's load stands priced against its own traffic. The default serve is the summary: the latest day's figures as the headline and the last seven days; --all carries every day the series holds. --host narrows the read to one host's rows.",
        "host_load_cmd",
        args=(
            Arg("all", kind="flag", help="Carry every day the series holds, not the last seven."),
            Arg("host", help="One host's rows only (default: every host's)."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="read",
    ))


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_9
