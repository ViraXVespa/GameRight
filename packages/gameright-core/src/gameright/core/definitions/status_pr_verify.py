"""Core's status command definitions, from ``status pr-verify`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down


def register_status_pr_verify(registry: Registry) -> None:
    registry.register(
        Command(
            name="pr-verify",
            group="status",
            help="A PR's merge verdict: the canonical check-runs read (--check-runs) judged by the fixed rules — settled runs only, failures dominating, an empty read is no state — with the PR read (--pr-read), a merged one making the landing verdict. With --serve URL, the serve's composition instead (no GitHub API spent, issue #1698). With no door named, the door derives from the surface's chain enrollment (issue #1812): the chain's composition where a standing serve answers, else the file form's over the handed reads; the outcome in the fields as enrollment. On a red verdict, each failing judged check prints its conclusion and the source's fail reason, or a reason-unavailable line where it has none (issue #1842); other verdicts print none. Reads only.",
            handler="gameright.core.statusprverify:pr_verify",
            args=(
                Arg(
                    "check-runs",
                    help="A file holding the check-runs read (JSON, the get_check_runs shape: a check_runs list; the connector's envelope is unwrapped one level).",
                ),
                Arg(
                    "pr-read",
                    help="A file holding the pull-request read (JSON, the pull_request_read shape) whose state, merge instant and mergeable_state the verdict judges from; without it mergeability stands unread and nothing certifies.",
                ),
                Arg(
                    "issue-read",
                    help="A file holding the closing issue's read (JSON), judged only when the PR read stands merged: the landing's issue half. Without it that half stands unread, named on the verdict.",
                ),
                Arg(
                    "serve",
                    help="The signal serve's URL: ask it for the verdict composed from the layer's record (issue #1698), instead of handing reads. Names its PR with --repo and --pr. Omit it and the door is derived from the surface's enrollment in the chain (issue #1812) whenever the ask names --repo/--pr or names nothing.",
                ),
                Arg(
                    "repo",
                    help="The repo the serve form names, OWNER/REPO.",
                ),
                Arg(
                    "pr",
                    help="The PR number the serve form names.",
                ),
                Arg(
                    "issue",
                    help="The closing issue number the serve form names, judged only for a landing.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="landing-receipt",
            group="status",
            help="Assemble the standard landing receipt for one PR or a set (issue #1041) from live reads through gh: the PR read, its head's whole check-runs read, one read per issue the PR's record links, and the head branch's standing — composed with pr-verify's own verdict over the same reads, every fact traced to its read and a fact no read settles named unsettled. Judges nothing, writes nothing. Reads only.",
            handler="gameright.core.statusprreceipt:landing_receipt",
            args=(
                Arg(
                    "pr",
                    many=True,
                    help="A PR to receipt: NNN (its repo is --repo's) or OWNER/REPO#NNN; repeatable — a set assembles one receipt per PR in one run.",
                ),
                Arg(
                    "repo",
                    help="The repo (OWNER/REPO) a bare --pr number belongs to. A --pr in OWNER/REPO#NNN form names its own repo and wins.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="record-append",
            group="status",
            help="Append a dated entry to an agent record file and maintain its index (issue #1049): the entry (--title under the calendar date of --at, an ISO 8601 instant) is filed as a block in the file's standing format and its line written or refreshed in the index — a separate file (INDEX.md beside the record by default) or a section of the record itself, the format stated by --config (a TOML file: heading and index_line templates, one index placement), never by code. Append-only and safe to re-run: an entry is its date and title, a standing block is never rewritten, a standing index line is refreshed in place, and a target whose standing form the format cannot match is refused in plain words, its bytes untouched.",
            handler="gameright.core.statusrecord:record_append",
            args=(
                Arg(
                    "file",
                    help="The record file the entry is appended to; created when it does not stand, in a directory that does.",
                ),
                Arg(
                    "title",
                    help="The entry's title: with the --at date, the entry's whole identity — a re-run under the same pair appends nothing.",
                ),
                Arg(
                    "entry",
                    help="The entry's text, filed exactly as handed (taken line-wise, edge blank lines trimmed). Name it once: this or --entry-file.",
                ),
                Arg(
                    "entry-file",
                    help="A file holding the entry's text; the other form of --entry.",
                ),
                Arg(
                    "at",
                    help="The entry's timestamp, an ISO 8601 instant; its calendar date, read in its own offset, dates the entry (default: the current UTC instant).",
                ),
                Arg(
                    "config",
                    help="The record file's format config (TOML): heading and index_line templates naming {date} and {title} (either also {timestamp}), and at most one of index_file / index_heading. No config stands on the stated defaults.",
                ),
            ),
            access="write",
            posture=stand_down(
        "The record-append surface", "its append to the record file"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_pr_verify
