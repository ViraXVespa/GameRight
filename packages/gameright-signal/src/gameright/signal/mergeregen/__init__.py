"""Merge-event regeneration (GR #1591, the direction's
fifth leg): the chain's own merge event fires the standing
render act, so no seat pays a manual merge-up for a shared
generated surface again.

The direction's words: "programmatic signal events that
regenerate the generative files whenever a PR merges into
main (or configured target branch[es])". The specimen
stands on the issue's face: Grok Build's two lane PRs both
re-derived the same baselines over the same main; the
second to land left the first's branch stale on the shared
generated file, and a tending seat paid a manual merge-up
plus re-derivation — the exact cure this leg exists to
make unnecessary, paid by hand for every sibling PR until
the leg lands.

What stands already, and what this module is not:

- **The render act stands** — gameright-core's
  ``generate_all_run`` (``gameright setup generate``'s
  remake half): every branch-rendered surface the merge
  driver declares, rendered over a tree through the one
  render dispatch, each render run twice and required to
  settle, what the renders changed staged in the index.
  The remake already stands the publish set outside
  itself (GR #2027's settled form: the registry
  surfaces, the code map, the roadmap and the showcase
  render at the Pages publish and stand unversioned, so
  no landing act carries them) — this consumer's object
  is the branch-rendered remainder, the baselines and
  the workflows. Seats fire it by hand before a PR opens
  and again at landing merge-ups. This module duplicates
  none of it; it reaches it.
- **The freeze stands** — the merge itself, per GR #1403's
  design record (``design/freeze-pull-generate.md``): a
  merge to the target branch fixes the source tree the
  render judges. The record's own build named a workflow
  on the push as the trigger; the direction's extension
  re-homes the trigger in the chain, and the journal form
  is the safer one: a render commit is a push but not a
  merge, so a trigger keyed on the merge event cannot
  loop on its own output, where the push form needed its
  path exclusions to say the same thing.

What this module is: the trigger and its record.

- **The derivation is the journal's own.** A run reads the
  journal forward from its cursor for ``pr.merged`` events
  on configured repos. Each merge resolves live before any
  act (§3.7's discipline, the board router's own form):
  the PR's record names its base branch and its merge
  commit, and the fire judges those, never the event's
  summary prose. A merge into a branch the target does not
  configure is not this trigger's fire — it is named in
  the run's report and earns no event.
- **The act is the standing act, fired on a managed
  checkout.** Each target names its own checkout — the
  trigger's tree, never a seat's. The act positions it at
  the target branch's current head — the merged tree as
  it stands, the merge commit inside it (a head that has
  advanced past the merge has subsumed it, and its own
  fire will read the render this one leaves; positioning
  back at the merge commit would re-render a tree the
  branch has already moved past and strand the render
  commit behind the head it must land on). The outcome
  records both the merge commit and the head judged, so
  the two are never confused. The act runs the remake
  with no pull (the positioning is the pull), and commits
  what the renders changed to the target branch and
  pushes. The render identity is declared, never invented:
  the target's record names it, or the checkout's own git
  configuration carries it; where neither stands the act
  refuses in plain words rather than authoring a commit
  under a name nobody declared.
- **Every fire earns exactly one outcome event**, keyed
  ``regen:<repo>:pr:<n>``: ``regen.rendered`` (the act
  regenerated and committed; the render commit and the
  remade surfaces stand in its record), ``regen.current``
  (the read fired and the merged tree already stood
  current — the stand-down, journal-visible as its own
  fact, not an absence), or ``regen.failed`` (the act
  could not complete: the live read unreadable, the PR
  standing unmerged under its own merge event, the
  checkout dirty or unpositionable, the render refused,
  the commit or the push refused — the failure's plain
  words stand in the event, because this house has buried
  enough silent legs). A failed fire lags the surfaces,
  never breaks the sources (the design record's guard):
  the merged tree stands regardless, the failure stands
  in the journal where it is seen, and the next merge's
  fire re-derives the whole tree, the hand cure
  (``gameright setup generate`` in the checkout) standing
  beside it.
- **Idempotence is derived, not remembered.** An outcome
  stands in the journal under its fire's key; a run that
  re-reads a merge (its cursor written after the outcome,
  or lost) finds the outcome in its own window and stands
  the fire down. The cursor is a reading bound, never the
  record of what fired.
- **The run writes no receipt for itself** (GR #1728, the
  receipts rule): each fire's outcome stands in its own
  event — rendered, current, or failed in plain words — and
  the run that carried them is a successful firing, which
  stands untracked; its trace is the journal's history of
  the outcomes it wrote.

The run's form is the chain's one-shot form (the figure
reconciliation pass's shape): a report run fires nothing
and appends nothing — it names the fires standing due;
under ``--apply`` the acts run and the outcomes append.
The deployment's cycle is what calls it standing; that
wiring, the targets record's live contents, and the
render identity's push standing under branch protection
are the deployment act, named in the landing record.
"""
from __future__ import annotations
from ..ghaccess import run_gh as run_gh  # noqa: F401  (the original module imported it)
from .actuate import actuate  # noqa: F401
from .outcome import (
    RegenOutcome,  # noqa: F401
    outcome_event,  # noqa: F401
)
from .run import (
    RegenRun,  # noqa: F401
    run_regen,  # noqa: F401
)
from .targets import (
    COMMIT_SUBJECT,  # noqa: F401
    CURRENT,  # noqa: F401
    FAILED,  # noqa: F401
    INGRESS,  # noqa: F401
    MergeFire,  # noqa: F401
    OUTCOME_TYPES,  # noqa: F401
    PrFact,  # noqa: F401
    RENDERED,  # noqa: F401
    RegenTarget,  # noqa: F401
    _gh_runner,  # noqa: F401
    fire_key,  # noqa: F401
    parse_targets,  # noqa: F401
    plan_fires,  # noqa: F401
    read_pr_fact,  # noqa: F401
)
