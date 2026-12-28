"""Core's status command definitions, from ``status about`` onward."""
from __future__ import annotations

from ..registry import (
    Arg,
    Command,
    Registry,
    DRY,
    DRY_FORM,
    READ_FORM,
    flag,
    handler_wired,
    read_form,
    stand_down,
)

from .about import register_about


def register_status_about(registry: Registry) -> None:
    register_about(registry, "status")
    registry.register(
        Command(
            name="packet",
            group="status",
            help="Poll the watched repos and write one status packet, windowed per requester since its last run.",
            handler="gameright.core.statuspacket:packet",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml, the watermark state, and the packet output (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool and output mode — and its own watermarks, so one agent's pull never consumes another's delta. An unconfigured name watches the default pool under its own watermarks.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
                Arg(
                    "mode",
                    choices=("rolling", "archive"),
                    help="Output mode for this run, overriding the profile's: rolling keeps one status-packet.json holding the latest run; archive keeps one stamped file per run under status-packets/.",
                ),
                Arg(
                    "read",
                    choices=("checkout", "github", "db"),
                    help="Roadmap read source for this run, overriding the profile's and the config's: checkout reads each repo's design/roadmap.yaml from the local checkout named in design/status.yaml (checkouts:); github reads it from the repo's default branch on GitHub, so a stale or missing local checkout cannot freeze the numbers; db reads the signal domain's prepared views on PostgreSQL (issue #1845) — a db read that cannot answer fails named and never falls back to a stamp.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Build the packet and print the summary, but write nothing: no packet file, no watermark movement.",
                ),
            ),
            access=lambda a: not flag(a, "dry_run"),
            posture=handler_wired(READ_FORM),
        )
    )
    registry.register(
        Command(
            name="report",
            group="status",
            help="Generate the packet and render the status report: the packet's clocks, Active Work from the driver checkpoint, and the Progress lines; the only hand-written input is the bullets file the config names.",
            handler="gameright.core.statusreport:report",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml, the watermark state, and the packet output (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its deadlines, and its checkpoint/bullets paths — and its own watermarks, so one agent's pull never consumes another's delta. An unconfigured name watches the default pool under its own watermarks.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
                Arg(
                    "mode",
                    choices=("rolling", "archive"),
                    help="Output mode for the generated packet, overriding the profile's: rolling keeps one status-packet.json holding the latest run; archive keeps one stamped file per run under status-packets/.",
                ),
                Arg(
                    "read",
                    choices=("checkout", "github", "db"),
                    help="Roadmap read source for the generated packet, overriding the profile's and the config's: checkout reads each repo's design/roadmap.yaml from the local checkout named in design/status.yaml (checkouts:); github reads it from the repo's default branch on GitHub; db reads the signal domain's prepared views on PostgreSQL (issue #1845) — a db read that cannot answer fails named and never falls back to a stamp.",
                ),
            ),
            access="write",
            posture=stand_down(
        "The status report surface", "its report generation"
    ),
        )
    )
    registry.register(
        Command(
            name="populate",
            group="status",
            help="The Status Update flow's first request (issue #961): perform the packet read, advance the watermarks to each repo's read finish, and write the staging file plus one PR report file per tracked repo under status-flow/.",
            handler="gameright.core.statusflow:populate",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml, the watermark state, and the status-flow/ output (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its deadlines, and its checkpoint path — and its own watermarks, so one agent's pull never consumes another's delta. An unconfigured name watches the default pool under its own watermarks.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
                Arg(
                    "mode",
                    choices=("rolling", "archive"),
                    help="Output mode for the generated packet, overriding the profile's: rolling keeps one status-packet.json holding the latest run; archive keeps one stamped file per run under status-packets/.",
                ),
                Arg(
                    "read",
                    choices=("checkout", "github", "db"),
                    help="Roadmap read source for the generated packet, overriding the profile's and the config's: checkout reads each repo's design/roadmap.yaml from the local checkout named in design/status.yaml (checkouts:); github reads it from the repo's default branch on GitHub; db reads the signal domain's prepared views on PostgreSQL (issue #1845) — a db read that cannot answer fails named and never falls back to a stamp.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Build the staging and print the summary, but write nothing: no flow files, no watermark movement.",
                ),
            ),
            access=lambda a: not flag(a, "dry_run"),
            posture=read_form(DRY, DRY_FORM, specimens=({}, {"dry_run": True})),
        )
    )
    registry.register(
        Command(
            name="generate",
            group="status",
            help="The Status Update flow's second request (issue #961): compose the report from populate's staging file and the caller's notables file (JSON, per-repo separated) and write it as an editable file under status-flow/. Moves no watermark.",
            handler="gameright.core.statusflow:generate",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds the status-flow/ staging file populate wrote (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): names the staging file to compose from — staging-<requester>.json, populated for that same requester.",
                ),
                Arg(
                    "notables",
                    help="The caller's notables file: JSON, {\"repos\": {\"owner/name\": [\"<bullet>\", ...]}} — the notable work per repo, written from the PR report files populate produced. Without it the report composes with no Notable Work sections.",
                ),
                Arg(
                    "out",
                    help="Where the composed report is written (default: status-flow/report-<requester>.md in the watching tree).",
                ),
            ),
            access="write",
            posture=stand_down(
        "The status generate surface", "its report file write"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_about
