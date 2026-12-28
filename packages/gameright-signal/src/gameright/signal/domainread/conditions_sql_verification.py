from __future__ import annotations
from .conditions_declare import FIRED, Branch


# The proof-less closure's standing picture (GR
# #1579's detector, GR #1205's detector half in the
# domain layer's ground): an issue standing closed
# on the platform whose closure carries no
# verification outcome — the close the old form
# performed as a merge consequence, or a hand's
# close, standing unexamined by anything but a
# reader's attention until this branch. It stands
# in three forms, named in the ground: no entry at
# all (the issue never entered verification — its
# close is proof-less whole); an entry standing
# unoutcomed (the landing entered verification and
# the platform closed the issue ahead of its
# outcome — the GR #2143 shape, a close corrected
# by hand three hours after it landed, standing
# here as a derivation instead); and a failed
# outcome the close stands over. A passed outcome
# on a partial entry does not clear the branch:
# the landed part verified, and the issue stands
# closed over a remainder that never landed — the
# ground names the remainder. A passed full
# outcome clears it; so does the platform's
# reopening.
#
# The epoch bound is the state's own first entry:
# a close before the verification state stood is
# the old world's, and the detector — which exists
# to catch this state's bypasses — does not reach
# back for it. While no entry stands, the branch
# pictures nothing. The branch carries the fired
# posture: the pass carries each standing instance
# to main through the wake fabric, once per close,
# and the cure is the outcome's recording (or the
# reopening) — the verification the closure
# skipped, performed as the deliberate act it
# now is.
_VERIFICATION_BRANCH = """SELECT 'closed-without-verification', 'issues', i.id,
       r.owner || '/' || r.name || '#' || i.number,
       CASE
           WHEN v.id IS NULL THEN
               'the issue stands closed and no'
               ' verification entry stands for it —'
               ' its closure carries no verification'
               ' outcome (GR #1579)'
           WHEN v.outcome IS NULL THEN
               'the issue stands closed ahead of its'
               ' verification: the landing entered'
               ' verification at ' || v.entered_at::text
               || ' and no outcome stands recorded —'
               ' its closure carries no verification'
               ' outcome (GR #1579)'
           WHEN v.outcome = 'failed' THEN
               'the issue stands closed and its'
               ' verification failed: the outcome'
               ' returned it to the work at '
               || v.outcome_at::text || ' and the'
               ' close stands over the failure'
               ' (GR #1579)'
           ELSE
               'the issue stands closed over a'
               ' remainder its landing declared'
               ' partial: ' || v.remainder || ' — the'
               ' landed part verified, the remainder'
               ' never landed (GR #1579)'
       END,
       i.closed_at
FROM issues i
JOIN repositories r ON r.id = i.repository_id
LEFT JOIN LATERAL (
    SELECT * FROM issue_verifications e
    WHERE e.issue_id = i.id
    ORDER BY e.entered_at DESC, e.id DESC
    LIMIT 1
) v ON true
WHERE i.state = 'closed'
  AND i.closed_at IS NOT NULL
  AND i.closed_at >= (
      SELECT min(entered_at) FROM issue_verifications)
  AND (v.id IS NULL OR v.outcome IS NULL
       OR v.outcome = 'failed' OR v.partial)"""


#: This module's declaration (GR #2356): the
#: kind's branch and posture, stated once here;
#: the composition in conditions_sql discovers
#: it, and the reconciler's firing set composes
#: from it.
BRANCHES = (
    Branch("closed-without-verification",
           _VERIFICATION_BRANCH, FIRED),
)
