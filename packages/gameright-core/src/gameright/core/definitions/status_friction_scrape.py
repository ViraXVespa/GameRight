"""Core's status command definitions, from ``status friction-scrape`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, flag, read_form


def register_status_friction_scrape(registry: Registry) -> None:
    registry.register(
        Command(
            name="friction-scrape",
            group="status",
            help="The friction scrape's ledger: name the pool entries no scrape has dispositioned (--pool against --state's consumed set), or record dispositions (--record, --run); consumption hides an entry from the other path. The append hook fires on the --fired set. Writes only on the acts.",
            handler="gameright.core.statusfrictionact:friction_scrape",
            args=(
                Arg(
                    "pool",
                    required=True,
                    help="The friction pool: the house file the desks append entries to, read fresh.",
                ),
                Arg(
                    "state",
                    required=True,
                    help="The consumed-set state file: the headings of entries a scrape has dispositioned, in its run sections. Absent means nothing consumed yet; the consume act creates it.",
                ),
                Arg(
                    "fired",
                    help="The append hook's fired-set file (a JSON list of headings): the read names the fire set — pending entries not yet in it — beside the pending set.",
                ),
                Arg(
                    "record-fired",
                    kind="flag",
                    help="Record this run's fire set into the fired-set file. The hook's real runs pass it; a dry run never does, so a dry run consumes no detection.",
                ),
                Arg(
                    "record",
                    many=True,
                    help="A disposition to record in the consumed set: HEADING — NOTE, the heading verbatim from the pool. Repeatable. With --run, the run is the consume act and no pending read prints.",
                ),
                Arg(
                    "run",
                    help="The consume act's run label: the state file's new section heading (e.g. \"2026-12-15 scrape (append trigger)\"). Required with --record.",
                ),
            ),
            access=lambda a: bool(a.get("record")) or flag(a, "record_fired"),
            posture=read_form(
        (("record", None), ("record_fired", False)),
        "the scrape, without its records", specimens=({"record": "hit"}, {})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_friction_scrape
