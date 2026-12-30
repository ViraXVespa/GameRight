"""The judging install: which installed distribution produced a verdict.

Local verdicts come from whichever install a wrapper locates,
standing on different versions and registries (the incorporation
proposal's judging-installs exhibit, adoption item 5). A verdict
that does not name the install that produced it cannot be weighed:
a PASS from an install too old to carry the surface it judged is
the vacuous pass in install shape, the #64 doctrine's twin. This
module is the floor the proposal names — not a minimum version
(the house installs latest-always and pins nothing; an older
install that names itself and carries the surface judges
legitimately), but nameability plus coverage:

- ``judge_for`` derives the judging install at run time from the
  running interpreter's installed distribution metadata — never a
  string the caller supplies. No distribution carries a handler
  module → no judge (``None``).
- The gate (``dispatch``, the one handler-invocation layer both
  dispatch paths — CLI and MCP server — pass through) refuses in
  plain words, before the handler runs, when there is no judge; a
  gated verdict that runs carries the judge on its RESULT line —
  ``judged_by``, ``judge_version``, ``judge_via``. (The doc roadmap
  handler gates its own ``check`` in-handler; the dispatch gate
  binds only the prove group, so no verdict is stamped twice.)
- A judge also carries its provenance: the source an install
  records for itself (its ``direct_url`` — the checkout a
  land-and-review install was built from, editable or not).
  ``judge_currency`` weighs that source's head against the tree
  under judgment: a judge standing behind the tree it judges
  reads the tree's declarations with yesterday's readers, and
  its verdicts are the instrument's findings, not the tree's
  (issue #1761). Where the tree stands in another repo — its
  history cannot weigh the judge at all — the currency is
  weighed on the judge's own line, the source head against
  its own repo's standing head read from the source
  checkout's remote-tracking refs, and reads
  ``foreign-current`` / ``foreign-stale`` in that form
  (issue #2876). A consumer that weighs a verdict reads the
  currency with it; a judge that cannot establish its
  provenance stands ``unknown``, never silently current.
"""
from __future__ import annotations
from .dispatch import (
    dispatch,  # noqa: F401
    is_verdict_command,  # noqa: F401
    judge_currency,  # noqa: F401
    source_head,  # noqa: F401
    source_standing_head,  # noqa: F401
    unnamed_refusal,  # noqa: F401
    verdict_fields,  # noqa: F401
)
from .records import (
    ABOUT_HANDLER,  # noqa: F401
    DistRecord,  # noqa: F401
    Judge,  # noqa: F401
    _MetadataNotFound,  # noqa: F401
    _direct_url_root,  # noqa: F401
    _editable_root,  # noqa: F401
    _is_under,  # noqa: F401
    _norm,  # noqa: F401
    candidate_names,  # noqa: F401
    dist_records,  # noqa: F401
    judge_for,  # noqa: F401
)
