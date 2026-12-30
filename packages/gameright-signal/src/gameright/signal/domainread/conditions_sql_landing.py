from __future__ import annotations
from .conditions_declare import FIRED, Branch


#: The verdict/landing exceptions, pictured (GR
#: #2535, leg C): a landing is machinery — a
#: settled-green armed pull request lands without a
#: hand, and a red standing is a desk's read, not a
#: seat's discovery — so the two standings that
#: break the form picture themselves here, in the
#: delivery-unactuated branch's form: FIRED, with no
#: escalation lead (the instance's consumer is the
#: desk's uptake through the wake, not a decision
#: forced on the Author). Both branches judge as
#: pr_verdict judges (GR #1899's carried set: the
#: facts naming the standing head, or naming none —
#: the transitional form), so a verdict the serve
#: can compose is a standing these branches can
#: picture, in the same facts. The record's shape is
#: name -> suite -> fact since GR #2593 (a bare fact
#: standing is the pre-cure form, read as the name's
#: suite-less standing); the branches flatten both
#: levels and judge per entry over the per-suite
#: standings. One corner parts an aggregate from
#: the verdict's cluster rule — an older suite's
#: unsettled entry beside a newer suite's settled
#: green, no failure standing, where the rule lets
#: the newest cluster rule and the verdict reads
#: green: the branches read the older entry as
#: standing, so they can stay silent there, and
#: never picture a standing the verdict contradicts
#: in the failing direction — wherever a failure
#: stands, the failing entries are the judged
#: set's own.


#: The green half: an open, non-draft pull request
#: whose judged set stands settled and green, with
#: arming standing, pictured thirty minutes past
#: its settlement. The bound stands beside
#: stale-course's thirty minutes, the family's
#: pull-request movement bound: a clean landing's
#: whole open-to-merge span runs in single minutes,
#: so a settled, armed, green pull request standing
#: unlanded thirty minutes past its settlement is
#: past any ordinary landing — the merge movement
#: lost, the landing consumer down, or the arming
#: read false, each a desk's exception to read. The
#: arming requirement is load-bearing: an unarmed
#: green standing open is a hand's hold, not
#: machinery's miss, and the unarmed standing
#: already pictures as pr-unarmed (GR #2534). The
#: draft exclusion mirrors that branch's
#: discipline: the house's standing form opens
#: drafts and holds them across check-in spans, and
#: a draft's settlement lands nothing. `since` is
#: the settlement — the latest judged fact's stamp,
#: the moment the landing was owed from.
_GREEN_UNLANDED_BRANCH = """SELECT 'pr-green-unlanded', 'pull_requests',
       m.pr_id,
       m.owner || '/' || m.name || '#' || m.number::text,
       'the pull request stands settled green on '
       || 'its head — every judged check completed, '
       || 'none failing — with auto-merge armed, and '
       || 'the landing the machinery owes it has not '
       || 'stood in the thirty minutes since its '
       || 'settlement at ' || m.settled_at::text
       || ': a settled-green armed pull request '
       || 'lands as machinery in minutes; standing '
       || 'open past the bound, the landing is the '
       || 'exception, and it names itself (GR #2535)',
       m.settled_at
FROM (
    SELECT p.id AS pr_id, p.number,
           r.owner AS owner, r.name AS name,
           count(*) AS judged,
           bool_and(e.value ->> 'state' = 'completed')
               AS settled,
           bool_or(e.value ->> 'state' = 'completed'
               AND COALESCE(e.value ->> 'conclusion',
                            '')
                   NOT IN ('success', 'skipped',
                           'neutral')
               AND NOT e.displaced
           ) AS any_failing,
           max(NULLIF(e.value ->> 'updated_at', '')
               ::timestamptz) AS settled_at
    FROM pull_requests p
    JOIN repositories r ON r.id = p.repository_id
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
                     AND COALESCE(g.value ->> 'head_sha',
                                  '')
                         = COALESCE(e.value
                                    ->> 'head_sha', '')
                     AND NULLIF(g.value ->> 'started_at',
                                '')::timestamptz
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
      AND p.draft IS NOT TRUE
      AND p.armed IS TRUE
      AND COALESCE(e.value ->> 'head_sha', '')
          IN ('', p.head)
    GROUP BY p.id, p.number, r.owner, r.name
) m
WHERE m.judged > 0 AND m.settled AND NOT m.any_failing
  AND m.settled_at IS NOT NULL
  AND m.settled_at
      < clock_timestamp() - interval '30 minutes'"""


#: The failing set in every branch of this module
#: judges standing facts alone (GR #2923): a
#: completed fact displaced by a successor — a
#: fact of the same name on the same head that
#: started after its completion — counts
#: toward no failing set here; the expansion marks
#: each fact's displacement beside it.
#:
#: The red half: an open pull request whose judged
#: set stands settled with a failing conclusion,
#: pictured one hour past the latest failing fact's
#: completion. stale-course's red leg already
#: pictures a settled red at thirty minutes — over
#: the facts that name the standing head, its
#: ground the course gone quiet. This branch judges
#: in the verdict's own form, so it also pictures
#: the reds stale-course's aggregate cannot count:
#: the transitional facts, carrying no head, which
#: pr_verdict judges and the head-keyed aggregate
#: never sees. Its bound is the standing hour, the
#: family's bound for a standing that wakes a hand
#: (delivery-unactuated, claim-check-red and
#: pr-unarmed all price it): inside the hour a red
#: is a seat's ordinary cure in flight; past it,
#: with no movement answering it, the red stands
#: unread and names itself. The seam with the
#: protocol-cure course stands as GR #2535's
#: Understanding names it: claim-check-red prices a
#: red's cause where the signature is claim-check;
#: this branch prices the standing itself, any red,
#: regardless of cause — the two compose. A failing
#: fact carrying no stamp carries no age: where no
#: failing fact stands stamped, the branch is
#: silent (GR #2446's discipline). `since` is the
#: latest failing fact's completion — the moment
#: the red stood in its current shape.
_RED_STANDING_BRANCH = """SELECT 'pr-red-standing', 'pull_requests',
       m.pr_id,
       m.owner || '/' || m.name || '#' || m.number::text,
       'the pull request stands settled red on its '
       || 'head — ' || m.failing_names
       || ' failing, the red complete at '
       || m.red_completed::text
       || ' — and the standing hour since the red '
       || 'stood has passed with nothing curing or '
       || 'answering it: the red stands unread, and '
       || 'it names itself (GR #2535)',
       m.red_completed
FROM (
    SELECT p.id AS pr_id, p.number,
           r.owner AS owner, r.name AS name,
           bool_and(e.value ->> 'state' = 'completed')
               AS settled,
           string_agg(DISTINCT n.key, ', ' ORDER BY n.key)
               FILTER (
               WHERE e.value ->> 'state' = 'completed'
                 AND COALESCE(e.value ->> 'conclusion',
                              '')
                     NOT IN ('success', 'skipped',
                             'neutral')
                 AND NOT e.displaced
           ) AS failing_names,
           max(NULLIF(e.value ->> 'updated_at', '')
               ::timestamptz) FILTER (
               WHERE e.value ->> 'state' = 'completed'
                 AND COALESCE(e.value ->> 'conclusion',
                              '')
                     NOT IN ('success', 'skipped',
                             'neutral')
                 AND NOT e.displaced
           ) AS red_completed
    FROM pull_requests p
    JOIN repositories r ON r.id = p.repository_id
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
                     AND COALESCE(g.value ->> 'head_sha',
                                  '')
                         = COALESCE(e.value
                                    ->> 'head_sha', '')
                     AND NULLIF(g.value ->> 'started_at',
                                '')::timestamptz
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
    GROUP BY p.id, p.number, r.owner, r.name
) m
WHERE m.settled AND m.failing_names IS NOT NULL
  AND m.red_completed IS NOT NULL
  AND m.red_completed
      < clock_timestamp() - interval '1 hour'"""


#: The composition conjunction (GR #2884): an
#: open, non-draft pull request in the composition
#: act's served scope (DepthDriver — the scope the
#: CompositionConsumer gates on, named here as the
#: consumer names it) standing with no arming
#: standing in the layer, its standing head's
#: judged set settled with a failing conclusion —
#: the shape PR #3163 stood in while its desk
#: priced the consumer's silence as a skipped fold.
#: The composition that would judge this head runs
#: only on an armed pull request (DD #3095: the
#: arming is the act's trigger), so the conjunction
#: names the owed act in its own text — the arming
#: — and the negative fact beside it: no fold was
#: skipped, and no composition has run on this
#: head. The branch judges the head's facts as
#: pr-red-standing judges them (the verdict's own
#: form, the transitional facts carried), scoped
#: to the served repo and the unarmed standing;
#: pr-unarmed pictures the opening's half of the
#: same standing (an unarmed opening, any repo,
#: regardless of its head), and this branch
#: pictures the composition's half — the two
#: compose, neither restates the other. The bound
#: is the standing hour past the red's completion,
#: the family's bound: inside it the arming is a
#: seat's ordinary act in flight; past it, the
#: conjunction stands unnamed by any machinery
#: unless it names itself here. A head whose red
#: has not settled does not picture — the branch
#: reads the conjunction in settled facts, and an
#: unsettled head's standing is the verdict's wait,
#: not this exception. `since` is the red's
#: completion — the moment the conjunction stood
#: whole.
_UNARMED_COMPOSITION_OWED_BRANCH = """SELECT 'pr-unarmed-composition-owed', 'pull_requests',
       m.pr_id,
       m.owner || '/' || m.name || '#' || m.number::text,
       'the pull request stands open in the '
       || 'composition act''s served scope with no '
       || 'auto-merge armed, and its head stands '
       || 'settled red — ' || m.failing_names
       || ' failing, the red complete at '
       || m.red_completed::text
       || ' — past the standing hour: the '
       || 'composition that would judge this head '
       || 'runs only on an armed pull request, so '
       || 'no composition has run on this head and '
       || 'no fold was skipped; the owed act is '
       || 'the arming, and it names itself '
       || '(GR #2884)',
       m.red_completed
FROM (
    SELECT p.id AS pr_id, p.number,
           r.owner AS owner, r.name AS name,
           bool_and(e.value ->> 'state' = 'completed')
               AS settled,
           string_agg(DISTINCT n.key, ', ' ORDER BY n.key)
               FILTER (
               WHERE e.value ->> 'state' = 'completed'
                 AND COALESCE(e.value ->> 'conclusion',
                              '')
                     NOT IN ('success', 'skipped',
                             'neutral')
                 AND NOT e.displaced
           ) AS failing_names,
           max(NULLIF(e.value ->> 'updated_at', '')
               ::timestamptz) FILTER (
               WHERE e.value ->> 'state' = 'completed'
                 AND COALESCE(e.value ->> 'conclusion',
                              '')
                     NOT IN ('success', 'skipped',
                             'neutral')
                 AND NOT e.displaced
           ) AS red_completed
    FROM pull_requests p
    JOIN repositories r ON r.id = p.repository_id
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
                     AND COALESCE(g.value ->> 'head_sha',
                                  '')
                         = COALESCE(e.value
                                    ->> 'head_sha', '')
                     AND NULLIF(g.value ->> 'started_at',
                                '')::timestamptz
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
      AND r.owner = 'ViraXVespa'
      AND r.name = 'DepthDriver'
      AND p.draft IS NOT TRUE
      AND p.armed IS NOT TRUE
      AND COALESCE(e.value ->> 'head_sha', '')
          IN ('', p.head)
    GROUP BY p.id, p.number, r.owner, r.name
) m
WHERE m.settled AND m.failing_names IS NOT NULL
  AND m.red_completed IS NOT NULL
  AND m.red_completed
      < clock_timestamp() - interval '1 hour'"""


#: This module's declarations (GR #2356): each
#: branch's kind and posture, stated once here;
#: the composition discovers them, and the
#: reconciler's firing and escalation sets
#: compose from them.
BRANCHES = (
    Branch("pr-green-unlanded", _GREEN_UNLANDED_BRANCH, FIRED),
    Branch("pr-red-standing", _RED_STANDING_BRANCH, FIRED),
    Branch("pr-unarmed-composition-owed",
           _UNARMED_COMPOSITION_OWED_BRANCH, FIRED),
)
