"""``gameright status issue-file`` and ``gameright
status issue-close``: the per-unit filing form
(GR #3059; design §2.5, statement 132).

Filing was the one act every unit performed from
memory: the kind headers (GR #2748's formats), the
Row line, the milestone fitted by charter and set
by PATCH after the create, the native blocked-by
and sub-issue forms, the one-argument close — the
design database's protocol census named the gap on
Census, Audit, and Report alike, and named this
course as the cure's home. The form stands here as
data (``forms.py``: the eight kinds' fields, each
filing unit's additions) and as one command whose
shape enforces it:

- **the form adjusts to the filing unit.**
  Census files in Census's form (its kinds state
  their population in their own header), Audit in
  Audit's (the evidence field required on the kinds
  that carry one), Report in Report's — Report's
  issue reporting standards carried by the form
  itself: a summary that actually contains a
  readable summary, standing apart from the title,
  and reproduction, evidence, and the unproven
  remainder as required fields on a bug.
- **Triage files nothing.** Its tooling is the
  board's reorganization flow — ``status
  issue-sort``, ``issue-route``, and their kin —
  a separate flow by the design's own statement,
  and the filing form refuses a Triage filing in
  plain words naming that flow.
- **every refusal stands before any write.** The
  kind's fields validated (required present,
  undeclared refused), the body's ``## Acceptance``
  head standing with its first line, the priority
  and task labels standing on the board, the
  milestone standing among the repo's milestones
  read with their charters. The kind label joins
  where the board carries it; where it does not —
  the board's standing form today, the kind labels'
  stand-up being GR #2769's open build — the kind
  stands in the header alone and the output face
  says so, as every standing filing carries it.
- **the acts stand in their order**: create (title,
  the composed body — header, Row line, the filer's
  sections — and the standing labels), the
  milestone's own PATCH, the sub-issue attach, the
  blocked-by links (both addressed by the issues'
  database ids, which the ledger home's normalized
  record now carries), and the read-back.

``status issue-close`` is the close's own form:
exactly one issue, its reason in the API's terms,
read back.

The commands read and act through the filing
client (``FilingClient``), composed over the
ledger home (``found.GhLedger``, issue #2994) —
the one place that takes the run's token from the
environment (``GITHUB_TOKEN``, else ``GH_TOKEN``);
the repo is ``--repo`` or ``GITHUB_REPOSITORY``.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status issue-file`` and ``status issue-close``
are **writes** — they create and close issues on
the repo they file into.
"""
from __future__ import annotations
from .commands import (  # noqa: F401
    issue_close,
    issue_file,
)
from .client import FilingClient  # noqa: F401
from .forms import (  # noqa: F401
    FILING_UNITS,
    KINDS,
    UNIT_NAMES,
    fields_for,
)
