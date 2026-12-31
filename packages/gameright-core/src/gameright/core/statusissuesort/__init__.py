"""``gameright status issue-sort``, ``gameright
status issue-event`` and ``gameright status
issue-route``: the board-organization actors (issue
#841).

GameRight verifies board organization — rows-check
compares every open issue's ``row:`` label cache
against its derivation record, and the claims checks
read whether issues stand where the claims say they
should — and ``status dispatch`` renders briefs. It
could not APPLY organization: the fixing rows-check
names ("fixing on sight stays the desks' act") had no
actor, and no sorter/router performed the verified
organization — assigning, labelling, routing issues
to their stated homes. DepthDriver's local
``tools/issue_sort.py`` and ``tools/route.py`` are
the placeholders this module replaces, in coupled
form: three commands an adopter wires into its own
board automation (``setup ci`` generates the
workflow for a tree carrying the sorter's settings
file, ``.github/issue-sort.yml``), judging every act
through the shipped checks' own reads, so an actor
can never disagree with the gate about what an issue
needs — an act is taken only where a check would
pass it, and every act is named on the issue it
touches.

**The sorter** (``issue-sort``, the periodic pass;
``issue-event``, the same per-issue pass aimed by
one runner event) walks a repo's open issues and
performs the mechanical half of the birth rule:

- **row-cache reconciliation** — rows-check's
  mechanical remedies, applied on sight, judged
  through ``statusrows.issue_entry`` itself: a
  record standing without its label gets
  ``row:<slug>`` applied; a label disagreeing with
  the record is relabelled to the record (dropped
  where the record says ``Row: none``); a
  multi-label issue is trimmed to the record's
  row. Only where the record's slug is declared in
  the board's own code-map rows vocabulary
  — an undeclared row is named on the issue, never
  labelled, since the check would still fail it.
  A board whose code-map cannot be read earns no
  row acts at all: the pass names the board
  unverified, as the check does, and never acts on
  a board it cannot judge.
- **the desk default** — where the settings declare
  a ``default_desk`` and no ``desk:`` label stands,
  it is applied and named as a default in the sort
  comment, so a default is never mistaken for a
  filer's answer. Fill-only: the sorter never moves
  a standing desk label — routing moves those.
- **namings** — what only a person can cure is
  named on the issue in the sort comment, in the
  check's own words: a label with no record under
  it, an undeclared row, a multi-label issue with
  no record to trim to. The comment also carries
  the **suggested row** where one derives — from
  the settings' template defaults keyed by a
  standing label, else from the code-map ownership
  of the files the body names — with its door from
  the tree's ``design/routes.yaml`` join. A
  suggestion, never the record (the Author's
  ruling the placeholder carries): it stands until
  a person confirms it.

**The router** (``issue-route``) selects a batch on
the derived axes — row (the derivation record
first, the ``row:`` cache label second; a cache
disagreeing with the derivation is named a stale
cache, the derivation winning), door (the tree's
routes.yaml join), state (the consolidated
vocabulary derived from the labels — ``blocked``,
``needs-design-decision``, ``awaiting-verdict``,
``waiting-external``, ``claimed``, the posture
states ``audit`` and ``blind``, and buildable,
which is a derivation, never a label), desk and
needs — prints the membership first, and only under
``--execute`` performs the route, in the claims
grammar's form: a comment whose first line is
``/route``, naming the destination desk and the
selection it rode, and the ``desk:`` label moved to
the destination in the same act. Exceptions and
underived records under a row selection are named,
never silently routed.

**State.** The sorter's state lives on the board:
the labels it reconciles, and small hidden markers
inside its own comments (``gr-issue-sort:``). Only
the sorter's own (bot) comments count as its state
— a quoted marker in a person's comment is prose,
not state — so a repeat pass over an unchanged
issue posts nothing, and a ``--dry-run`` pass
changes nothing at all. The route comment carries
its own marker (``gr-issue-route:``) as its
provenance.

**Settings.** ``.github/issue-sort.yml`` is the
opt-in, as ``.github/claims-sweep.yml`` is the
claims sweep's: a flat ``key: value`` file plus one
nested block. Honoured keys: ``desks`` (the board's
desk vocabulary, comma-separated — the router's
destinations validate against it where declared),
``default_desk`` (the sorter's standing default;
optional, and with **no built-in default** in the
coupled form — the placeholder's ``pool`` is
DepthDriver's own desk, not a harness default), and
``template_rows:`` (a standing label → the row slug
the sorter suggests for it). A malformed file is a
plain-words refusal — the actors judge nothing
under settings they cannot read. The commands read
and act through the sort client (``SortClient``),
composed over the ledger home (``found.GhLedger``,
issue #2994) — the one place that takes the run's
token from the environment (``GITHUB_TOKEN``, else
``GH_TOKEN``); the repo is ``--repo`` or
``GITHUB_REPOSITORY``.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status issue-sort``, ``status issue-event`` and
``status issue-route`` are **writes** — they post
comments and reconcile labels on the repo they
sort.
"""
from __future__ import annotations
from .commands import (
    issue_event,  # noqa: F401
    issue_route,  # noqa: F401
    issue_sort,  # noqa: F401
)
from .config import (
    CODEMAP_REL,  # noqa: F401
    CODEMAP_SOURCE_REL,  # noqa: F401
    CONFIG_REL,  # noqa: F401
    ROUTES_REL,  # noqa: F401
    ROUTE_MARK,  # noqa: F401
    SORT_MARK,  # noqa: F401
    STATES,  # noqa: F401
    is_bot,  # noqa: F401
    load_config,  # noqa: F401
    marker,  # noqa: F401
    parse_config,  # noqa: F401
    read_marker,  # noqa: F401
)
from .client import SortClient  # noqa: F401
from .route import (
    IssueRoute,  # noqa: F401
    route_comment,  # noqa: F401
    selection_text,  # noqa: F401
)
from .sorter import IssueSort  # noqa: F401
from .tables import (
    Tables,  # noqa: F401
    derive_row,  # noqa: F401
    derive_state,  # noqa: F401
    load_tables,  # noqa: F401
    named_paths,  # noqa: F401
    parse_doors,  # noqa: F401
    parse_owners,  # noqa: F401
)
