from __future__ import annotations
from datetime import timedelta
from .conditions_declare import FIRED, Branch


# The board's own red, as a condition (GR #2201): a
# systemic red — the same failing check set standing
# settled on three or more open pull requests of one
# repository at once. The branch derives it from the
# rows alone, in the read layer's own terms: per open
# pull request, the standing head's check facts on the
# row's checks jsonb, judged as pr_verdict judges
# them — a fact counts where the head it names is the
# row's (or names none, the transitional form); the
# request stands settled when every judged fact stands
# completed, and its failing set is the completed
# facts whose conclusions stand outside the green set
# (success, skipped, neutral). No log text stands
# anywhere in the derivation: the signature is the
# failing check-name set, the finest signature the
# layer carries — the checks jsonb holds run-level
# conclusions, never failing test names.
#
# Why the shared set is the systemic shape: a pull
# request's board runs the merge result against the
# base, so a red standing on the base reddens every
# open board with the same failing set on different
# heads. The layer holds no main subject — no row
# carries main's own runs — so the card's first form
# (main's required contexts settled red) has no row
# to read; this branch is its observable shape. The
# threshold is three: two boards sharing a set is a
# coincidence the house produces innocently (two seats
# red on their own work); three identical sets on
# three different heads name the board, not any one
# change — tonight's specimen stood at four to five
# (PRs #2193, #2195, #2196, #2197, #2199, each settled
# red on {prove, tests} from one landing debt on
# main, priced by the Author's screenshot and a hand
# log read — two hands performing a condition).
#
# The row keys on the group's earliest member pull
# request (table pull_requests), so the firing pass
# carries that row on the wake and the wake panel's
# standing derivation routes the wake to the
# repository's owning desk. `since` is the third
# member's failing-set completion moment — the moment
# the threshold stood, stable as later members join.
# The escalation past the standing hour is the firing
# pass's own second phase (domainconsume's
# conditions), not this branch's: the view pictures
# the standing; the pass carries its tiers.
#
# The failing set judges standing facts alone
# (GR #2923): a completed fact displaced by a
# successor — a fact of the same name on the same
# head that started after its completion —
# counts toward no member's failing set, in this
# branch as in the family's; the expansion marks
# each fact's displacement beside it.
_BOARD_RED_BRANCH = """SELECT 'systemic-red', 'pull_requests',
       g.first_pr_id,
       r.owner || '/' || r.name,
       'the board stands red on one root: '
       || g.members_count::text
       || ' open pull requests (' || g.refs_list
       || ') stand settled red on the same failing '
       || 'checks (' || array_to_string(g.failing, ', ')
       || ') — different heads, one failing set; the '
       || 'shared element is the base they all run '
       || 'against, so the red names the board, not '
       || 'any one change (GR #2201)',
       g.since
FROM (
    SELECT repository_id, failing,
           count(*) AS members_count,
           (array_agg(pr_id ORDER BY completed_at,
                        number))[1] AS first_pr_id,
           string_agg('#' || number::text, ', '
                      ORDER BY completed_at, number)
               AS refs_list,
           (array_agg(completed_at
                      ORDER BY completed_at))[3] AS since
    FROM (
        SELECT p.id AS pr_id, p.repository_id, p.number,
               array_agg(DISTINCT n.key ORDER BY n.key) FILTER (
                   WHERE e.value ->> 'state' = 'completed'
                     AND COALESCE(e.value ->> 'conclusion',
                                  '')
                         NOT IN ('success', 'skipped',
                                 'neutral')
                     AND NOT e.displaced
               ) AS failing,
               bool_and(e.value ->> 'state' = 'completed')
                   AS settled,
               max(NULLIF(e.value ->> 'updated_at', '')
                   ::timestamptz) FILTER (
                   WHERE e.value ->> 'state' = 'completed'
                     AND COALESCE(e.value ->> 'conclusion',
                                  '')
                         NOT IN ('success', 'skipped',
                                 'neutral')
                     AND NOT e.displaced
               ) AS completed_at
        FROM pull_requests p
        CROSS JOIN LATERAL jsonb_each(p.checks) AS n
        CROSS JOIN LATERAL (
            SELECT e.key, e.value,
                   EXISTS (
                       SELECT 1
                       FROM jsonb_each(
                           CASE WHEN jsonb_typeof(n.value)
                                         = 'object'
                                     AND n.value ? 'state'
                                THEN jsonb_build_object(
                                    '', n.value)
                                ELSE n.value END) AS g
                       WHERE g.key <> e.key
                         AND COALESCE(g.value
                                      ->> 'head_sha', '')
                             = COALESCE(e.value
                                        ->> 'head_sha', '')
                         AND NULLIF(g.value
                                    ->> 'started_at', '')
                             ::timestamptz
                             > NULLIF(e.value
                                       ->> 'updated_at', '')
                                ::timestamptz
                   ) AS displaced
            FROM jsonb_each(
                CASE WHEN jsonb_typeof(n.value) = 'object'
                          AND n.value ? 'state'
                     THEN jsonb_build_object('', n.value)
                     ELSE n.value END) AS e
        ) e
        WHERE p.state = 'open' AND p.head IS NOT NULL
          AND p.head <> ''
          AND COALESCE(e.value ->> 'head_sha', '')
              IN ('', p.head)
        GROUP BY p.id, p.repository_id, p.number
    ) members
    WHERE settled AND failing IS NOT NULL
      AND cardinality(failing) > 0
    GROUP BY repository_id, failing
    HAVING count(*) >= 3
) g
JOIN repositories r ON r.id = g.repository_id"""


#: This module's declaration (GR #2356): the board
#: red's kind and posture, stated once here; the
#: composition in conditions_sql discovers it, and
#: the reconciler's firing and escalation sets
#: compose from it — the escalation's lead-in is
#: zero, the since being the stop itself (GR
#: #2254).
BRANCHES = (
    Branch("systemic-red", _BOARD_RED_BRANCH, FIRED,
           escalate_lead=timedelta(0)),
)
