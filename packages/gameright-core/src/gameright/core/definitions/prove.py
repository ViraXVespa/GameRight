"""Core's prove command definitions."""
from __future__ import annotations

from ..registry import (
    ACTION_DRY_FORM,
    DRY,
    Arg,
    Command,
    Registry,
    flag,
    read_form,
    value,
)


def register_prove(registry: Registry) -> None:
    registry.register(
        Command(
            name="deps",
            group="prove",
            help="Check this machine against the toolsets' and the tree's deps manifests: every dep they need, found or missing.",
            handler="gameright.core.deps:deps",
            args=(
                Arg(
                    "root",
                    help="Tree whose carried deps declaration is judged with the toolsets' manifests (default: the tree the working directory stands in, found by walking up for the nearest deps declaration).",
                ),
                Arg(
                    "stood-down",
                    help="Programs the run's provisioning derivation stood down (comma-separated, issue #2844): a named program this machine lacks is reported as stood down on the derivation — no suite in the run consumes it — never counted missing. The CI tests job passes the derivation's stood-down set; a local run names none.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="tests",
            group="prove",
            help="The split test files' number allocation: a part that would take a numbered family's next number rides in its PR under a working name (test_<family>_next_<slug>.py), and land — the merge act, on the merged tree — assigns every standing working file its family's next number in landing order, as one mechanical commit; next advises the standing assignments.",
            handler="gameright.core.testsland:tests",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do: land the standing assignments as the merge act, or print them as advice (next).",
                    choices=("land", "next"),
                ),
                Arg(
                    "root",
                    help="Repo tree to work on (default: the project tree the working directory is in).",
                ),
                Arg(
                    "merged",
                    kind="flag",
                    help="Land only: run the assignment as the merge act, on the merged tree — every working file standing takes its family's next number from the merged tree itself, in landing order, as one mechanical commit. The only landing form: a branch-side assignment reads a base that can move before the merge, and the number it took can be taken again by a landing that slips in between.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Preview without writing anything: the landing step's assignments and the references that follow them (land).",
                ),
            ),
            access=lambda a: value(a, "action") == "land"
            and not flag(a, "dry_run"),
            posture=read_form(
                DRY,
                ACTION_DRY_FORM,
                specimens=({"action": "land", "merged": True}, {"action": "next"}),
            ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_prove
