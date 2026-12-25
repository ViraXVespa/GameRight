"""The Status Update flow (issue #961): the Author's two
requests, ``gameright status populate`` and ``gameright
status generate``.

Her flow, as she specified it (2026-12-17): a Status Update
request arrives; the caller sends a ``populate`` request to
the tool; the tool generates a staging file — everything
except the notable points — and a PR report file per tracked
repo; the caller reads the PR reports, writes the notable
work into a separate file (machine-readable, per-repo
separated); the caller sends the ``generate`` request; the
tool composes the report from the staging file and the
notables file and writes it as a file; the caller edits the
generated file and returns its contents verbatim.

``status report`` is the neighbouring form this replaces
for her flow: it regenerates the packet inside its own run
(so the delta window is consumed at composition time, not
fixed at request time) and delivers the report as stdout.
The packet machinery is populate's engine, adopted whole —
the packet build, its per-requester watermarks, its
cross-checks — reshaped to the flow's file forms, not
replaced.

The stated forms:

- **Populate fixes the window.** Populate performs the
  reading (the packet build, with the report's cross-checks
  riding, from inputs validated before generation exactly
  as ``status report`` validates them, so a broken input
  never consumes a window). The watermarks advance at
  populate, to each repo's own read finish (the stamp rule,
  issue #961); generate never touches the state file, so a
  report can be regenerated against the same window without
  consuming the next one.
- **The files** stand under ``status-flow/`` in the
  watching tree: ``staging-<requester>.json`` (the packet,
  the checkpoint's Active Work entries, and the roadmap
  memory as it stood before populate — everything generate
  composes from), one ``prs-<requester>-<Repo>.json`` per
  tracked repo (its window and its merged PRs; a repo whose
  read failed carries its problem there, never a fabricated
  empty list), and ``report-<requester>.md`` (generate's
  output, the file the caller edits and returns verbatim).
- **The notables file** is JSON: ``{"repos": {"owner/name":
  ["<bullet>", ...]}}`` — per-repo separated, machine
  readable. A repo the staging file does not carry, or a
  bullet that is not a non-empty string, refuses in plain
  words before anything is written.
- **The composition rule** (the finding on #961's face):
  the composed report carries live state — the clocks, the
  Active Work, the Completed Work counts, the live check
  findings — and standing history as counts, its
  enumeration left in the detailed output that owns it
  (the claims ledger renders composed here: collisions
  named, lapsed/released/malformed counted, the full lines
  in `gameright status claims-check`).

MCP classification (see ``gameright.core.mcp.ACCESS``):
both requests are **writes** — populate writes its files
and moves the watermarks; generate writes the report file.
"""
from __future__ import annotations
from .generate import (
    build_generate,  # noqa: F401
    generate,  # noqa: F401
)
from .paths import (
    FLOW_DIR_REL,  # noqa: F401
    FLOW_VERSION,  # noqa: F401
    PR_REPORT_KIND,  # noqa: F401
    STAGING_KIND,  # noqa: F401
    pr_report_path,  # noqa: F401
    report_path,  # noqa: F401
    staging_path,  # noqa: F401
)
from .populate import (
    build_populate,  # noqa: F401
    populate,  # noqa: F401
)
