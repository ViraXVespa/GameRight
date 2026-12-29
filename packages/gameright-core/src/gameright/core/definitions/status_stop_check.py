"""Core's status command definitions, from ``status stop-check`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry


def register_status_stop_check(registry: Registry) -> None:
    registry.register(
        Command(
            name="stop-check",
            group="status",
            help="The stop check (issue #1953): a stand-down's claims, checked in the act. Read the stand-down record (--record, the stand_downs: path, or stand-downs.json) fresh and judge every claim against the live thing — a gate's declaration and render, a classify list against its header, worker rows against their seats' ends, a parked queue against its staging, a stood-down derivation on its routes. A claim that does not stand is named with its defect; an untaken read is unverified, never a pass. Standalone only; stands nothing down, edits nothing. Reads only.",
            handler="gameright.core.statusstopcheck:stop_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --record names the record directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its stand_downs: path wins over the top-level one. Unused when --record names the record directly.",
                ),
                Arg(
                    "record",
                    help="The stand-down record to verify, named directly: overrides the configured stand_downs: path and the stand-downs.json default, and the config is not loaded at all.",
                ),
                Arg(
                    "tree",
                    help="The repo tree the record's claims stand in, overriding every entry's own tree: the form a specimen run over one tree takes.",
                ),
                Arg(
                    "serve",
                    help="The domain serve's base URL the rows leg fetches its composed state from (default: the status config's claims_domain url).",
                ),
                Arg(
                    "rows-read",
                    help="A file holding the serve's composed state read (JSON), taken in the act: the rows leg judges it instead of fetching. A read that cannot be read makes the leg unverified on that ground.",
                ),
                Arg(
                    "queue-read",
                    help="A file holding the desk queue's rows as the layer's own list act states them (JSON: a list of rows, or a mapping carrying them under rows): the queues leg judges them. Without it the leg is unverified.",
                ),
                Arg(
                    "surface",
                    many=True,
                    help="An extra invoking surface file the route leg searches (repeatable): a house cron body, a deployment unit — a surface outside the tree the derivation could still be invoked from.",
                ),
            ),
            access="read",
        )
    )


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_stop_check
