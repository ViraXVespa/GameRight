"""``gameright status cluster-report``: the Maintenance's
per-cluster report format, as data the tools emit and check.

The demo harness closed every cluster with the same report
(its BOT.md "After-cluster report"): the change, the bytes
before and after, the changelog, what still stood over the
floor, the next item, the rough edges. GameRight carried the
instruments but prescribed the format nowhere (harness audit
leg 2, absence 3); issue #274 then prescribed it in prose, in
the constitution the starter lays down (``protocol/
maintenance.md``, "The report"). This module is the format as
an enforceable thing (issue #276): the field list below is
the one source the emitted skeleton and the checker both
render from, so a cutter's report is produced in the format
rather than remembered in it.

Two modes, neither writes anything:

    emit (default)  print the report skeleton — the six
                    fields in the constitution's order, each
                    with its placeholder saying what it
                    carries. ``--job`` stamps a job id from
                    the tree's own constitution table into
                    the skeleton (an id the table does not
                    carry is refused in plain words; a tree
                    with no constitution is refused the same
                    way bot-status refuses — the format is
                    the constitution's).
    check           ``--check <file>`` validates a filled
                    report: every field present, in order,
                    and answered (an explicit "none" is an
                    answer; silence and a leftover template
                    placeholder are not); every Files-cut row
                    carrying a path and its bytes before and
                    after; the changelog path standing in the
                    tree; and — where the tree carries a
                    constitution — the job and next-job ids
                    standing in its table. Every problem is
                    named, all of them, in plain words: a
                    report that fails the format has not
                    closed its cluster. Without a constitution
                    the ids cannot be verified, and the
                    verdict says so (INFO at best) instead of
                    passing over an unverified reference.

What the checker does NOT do: re-measure the numbers. The
byte counts' provenance is the reporter's discipline (the
constitution: every number names the read that produced
it); the checker validates the format and the references it
can stand on — the ids against the tree's own table, the
changelog path against the tree.

One demo field does not carry: BOT.md's squash-merge
reminder. This house merges with merge commits, so the
reminder would prescribe a merge this repo does not make;
the constitution's six fields are the format here.

MCP classification (see ``gameright.core.mcp.ACCESS``): a
**read** — both modes only read and print.
"""
from __future__ import annotations
from .patterns import (
    REPORT_FIELDS,  # noqa: F401
    render_template,  # noqa: F401
)
from .check import check_report  # noqa: F401
from .emit import (
    cluster_report_cmd,  # noqa: F401
    emit_template,  # noqa: F401
)
