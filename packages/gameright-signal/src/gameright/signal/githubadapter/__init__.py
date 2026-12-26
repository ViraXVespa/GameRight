"""The GitHub adapter (plan §3.1) — the adapter of record for
GR #952 Tranche 2, as ruled on that issue's face (2026-12-17).

Brings GitHub's movement — issues, PRs, CI, comments across
DepthDriver, WhatDwellsBelow, and GameRight — into the journal as
§3.6 envelope events. Two intake paths, deliberately redundant (§2):

- **Webhook-first.** Deliveries are the primary intake: the
  subscribed set explicitly includes ``issue_comment`` and
  pull-request review comments, not only issue and PR state changes.
- **Polling as reconciliation fallback only.** The poller derives
  movement by diffing board snapshots read through ``sources/``'s
  ``GitHubSource`` protocol — for webhook deliveries that were
  missed, and for the transitions webhooks do not carry (a PR
  turning conflicted, a check rollup settling). It is the fallback
  that bounds a missed delivery's silence, never the mechanism.

Every event this adapter emits is ``observed`` provenance — both
paths are the observed path of §2 — and every ``source_key`` is a
function of the source record and the transition only, never of
the intake path, so the same movement arriving by webhook and by
poll derives the same ``dedupe_key`` and the router fires it once
(§3.6, §9 item 8). Keys are ISO-stamped: the stamp is the
transition's own time (an issue's close stamps its ``closed_at``,
an open its ``created_at``), rendered in GitHub's own timestamp
form on both paths.

A comment by the installation's principal is a first-class
movement event in its own right (§5 #19, settled on #952's face —
the plan settles it, it is not a ref on another event): the
principal's comments carry rulings, corrections, and flags, so a
comment from the principal emits ``principal.commented`` beside
the ordinary ``comment.created``, and the router re-derives the
issue's face state on arrival instead of waiting for a census.
The type names the role, never the person: the deployment
declares who its principal is (``AdapterConfig.principal_login``),
and the person rides in the event's refs as the comment's author.

Claims are read the way each board actually carries them (§4.0):
DepthDriver carries the ``claimed`` label, so its claims derive
from label transitions; GameRight and WhatDwellsBelow never
received the label, so their claims derive from the claim comments
themselves — a comment opening with ``/claim`` or ``/release``.
One derivation per board, so a claim that is both a label and a
comment still fires once. ``claim.released`` is derived on both
derivations — a released claim is movement, not an absence.

CI state comes from the PR's check rollup, read by the poller
through the record's ``checks`` word (``sources/``'s vocabulary:
success / failure / pending / none). Transitions into failure fire
``ci.red``; into success, ``ci.green``. A conflicted PR carries
its checks state in its event, and a conflicted PR whose rollup
word is ``none`` — zero CI runs — carries ``refs["checks"] == 0``
with the fact named in its summary, so the signal names the
standing diagnosis: conflict, not a CI failure (§5 #6). Webhook
``check_run`` deliveries derive the settled red (GR #1479):
one run's conclusion is not a settlement, so a completed
run's delivery is judged against the head's whole check set
— read live where the deployment wires the read — through
the watcher's verdict core, and only a settled red emits,
as ``ci.red`` under the poll path's own key. Red-so-far
emits nothing on this path. A settled green emits the
addressed wake (GR #1538): ``ci.wake``, once per PR
standing on the head whose referenced issue carries a
standing claim — the holder resolved live through the
source's holder read where the source offers one, the
judgment in ``ciwake``; an unheld settled green emits
nothing, so the green's silence is by addressing, not
by absence.

Conformance notes (the ruling's execution, 2026-12-17): the poll
path consumes ``sources/``'s records (``IssueRecord``,
``PRRecord``, ``CommentRecord``) through the ``GitHubSource``
protocol, so the fixture board drives the adapter exactly as the
live source does. ``PRRecord`` carries the rollup as a word, not a
count, so a checks count rides on an event only where the record
states it — the zero case above; other CI events carry the
rollup word as ``refs["checks_state"]``. The records carry no
html_url, so poll-path refs name the issue/PR number without a
URL; webhook refs keep the payload's. The module's live source
(``GhCliSource``) returns ``sources/`` records and populates the
fields the derivations read — mergeable, the checks word, review
comments — which ``sources/``'s own ``GhGitHubSource`` leaves
unset at this writing; the overlap is named on #952 for the desk
and the spine seat to settle, and this source retires into theirs
when it populates fully.

The adapter keeps no current-state store. Its poll state is
last-seen snapshots used for diffing only — intake scaffolding,
not a state copy (§1, settled item 2). If it were deleted
tomorrow the house loses nothing but the diff baseline; truth
stays on GitHub.
"""
from __future__ import annotations
from .adapter import (
    GitHubAdapter,  # noqa: F401
    poll_once,  # noqa: F401
)
from .comments import (
    PollState,  # noqa: F401
    _comment_events,  # noqa: F401
)
from .issues import _issue_poll_events  # noqa: F401
from .pulls import _pr_poll_events  # noqa: F401
from .vocabulary import (
    AdapterConfig,  # noqa: F401
    CLAIM_LABEL,  # noqa: F401
    CLAIM_VIA_ASSIGNMENT,  # noqa: F401
    CLAIM_VIA_COMMENT,  # noqa: F401
    CLAIM_VIA_LABEL,  # noqa: F401
    EVENT_TYPES,  # noqa: F401
    GATE_LABELS,  # noqa: F401
    Sink,  # noqa: F401
    iso_ts,  # noqa: F401
    parse_ts,  # noqa: F401
)
