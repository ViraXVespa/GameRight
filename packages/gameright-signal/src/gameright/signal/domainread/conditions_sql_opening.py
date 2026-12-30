from __future__ import annotations
from .conditions_declare import FIRED, Branch


#: The opening's failure class, minded (GR #2534,
#: leg 2): an opening that stands claim-less in
#: its effect or unarmed in its landing is the
#: protocol's own defect — the claim form and
#: the arming live in the house's texts and
#: carriers, not in any one author's care (the
#: Author's ruling, on the card) — and the class
#: stood invisible for spans of eleven to
#: fourteen hours on the census's four specimens
#: because nothing read it. These two branches
#: read it. Both judge on standing facts alone
#: and exclude nothing: a trigger's scope never
#: reads the failure class as an exclusion (leg
#: 3's disposition, standing on the card) — the
#: class is read here, by a minding condition
#: that wakes a hand. Both postures are fired,
#: with no escalation lead: an instance's
#: consumer is main's read of the wake and the
#: owning desk's uptake, not a decision forced
#: on the Author.


#: The claim half: an open pull request whose
#: standing head's checks stand settled with
#: claim-check in the failing set, pictured one
#: hour after the failing fact completed (the
#: displacement the sentence below names stands
#: implemented in the expansion's mark, GR #2923).
#: The
#: derivation is systemic-red's, per pull request
#: and without its threshold of three: per open
#: pull request, the standing head's check facts
#: on the row's checks jsonb, judged as pr_verdict
#: judges them — a fact counts where the head it
#: names is the row's (or names none, the
#: transitional form); the request stands settled
#: when every judged fact stands completed, and
#: its failing set is the completed facts whose
#: conclusions stand outside the green set. The
#: signature is the one named check, not a shared
#: set: claim-check is the board's own verdict on
#: the claim form (the body's closing form naming
#: an issue the author holds), and its red is the
#: class's first half standing in the open. The
#: bound is the standing hour — the same span
#: delivery-unactuated prices between an ack and
#: its uptake — on this ground: a claim cure is
#: one claim, one body edit and one push, minutes
#: of work for a seat that has been woken; the
#: census's reds stood eleven to fourteen hours
#: because nothing woke anyone. Inside the hour
#: the branch is silent, so an opening cured in
#: the ordinary course never pictures; a head
#: whose claim-check fact stands superseded by a
#: green one is no longer failing and never
#: pictures. `since` is the failing fact's own
#: completion moment — the moment the red stood.
_CLAIM_CHECK_RED_BRANCH = """SELECT 'claim-check-red', 'pull_requests',
       m.pr_id,
       m.owner || '/' || m.name || '#' || m.number::text,
       'the pull request stands settled red on '
       || 'claim-check — the claim form''s own '
       || 'check, completed at '
       || m.claim_completed::text
       || ' — and the standing hour a woken hand '
       || 'needs to cure it (one claim, one body '
       || 'edit, one push) has passed with the red '
       || 'standing and nothing waking anyone: '
       || 'the red is the protocol''s to mind, '
       || 'not its author''s to be found by '
       || '(GR #2534)',
       m.claim_completed
FROM (
    SELECT p.id AS pr_id, p.number,
           r.owner AS owner, r.name AS name,
           bool_and(e.value ->> 'state' = 'completed')
               AS settled,
           bool_or(n.key = 'claim-check'
               AND e.value ->> 'state' = 'completed'
               AND COALESCE(e.value ->> 'conclusion',
                            '')
                   NOT IN ('success', 'skipped',
                           'neutral')
               AND NOT e.displaced
           ) AS claim_failing,
           max(NULLIF(e.value ->> 'updated_at', '')
               ::timestamptz) FILTER (
               WHERE n.key = 'claim-check'
                 AND e.value ->> 'state' = 'completed'
                 AND COALESCE(e.value ->> 'conclusion',
                              '')
                     NOT IN ('success', 'skipped',
                             'neutral')
                 AND NOT e.displaced
           ) AS claim_completed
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
    GROUP BY p.id, p.number, r.owner, r.name
) m
WHERE m.settled AND m.claim_failing
  AND m.claim_completed IS NOT NULL
  AND m.claim_completed
      < clock_timestamp() - interval '1 hour'"""


#: The arming half: an open, non-draft pull
#: request with no arming standing, pictured one
#: hour past its opening. The branch reads the
#: write leg's facts (the same build's first
#: half): the draft standing and the armed
#: standing, folded by the standing upsert from
#: the PR read it already consumes, carried onto
#: standing schemas by the migration fragment at
#: the tail's eleventh place, in GR #2518's
#: presence-guarded form. A standing the layer
#: has never been told reads as no standing: an
#: unstated draft is not a stated draft (the
#: draft fact lands with the opening's own
#: delivery, in the board's form), and an
#: unstated arming is no arming standing. The
#: draft exclusion is load-bearing, not
#: decorative: the house's standing form opens
#: drafts and holds them across check-in spans
#: (90/150 minutes), so a branch without the
#: draft fact would picture the house's own
#: working form — the census's three specimens
#: were all ready, standing pull requests, and
#: the branch pictures exactly their shape.
#: `since` is the opening itself.
_PR_UNARMED_BRANCH = """SELECT 'pr-unarmed', 'pull_requests',
       p.id,
       r.owner || '/' || r.name || '#' || p.number::text,
       'the pull request stands open, not a '
       || 'draft, with no auto-merge armed — '
       || 'opened at ' || p.opened_at::text
       || ', past the standing hour since its '
       || 'opening: the arming the opening act '
       || 'itself carries never landed, and the '
       || 'span stood unnamed by any machinery '
       || '(GR #2534)',
       p.opened_at
FROM pull_requests p
JOIN repositories r ON r.id = p.repository_id
WHERE p.state = 'open'
  AND p.draft IS NOT TRUE
  AND p.armed IS NOT TRUE
  AND p.opened_at IS NOT NULL
  AND p.opened_at
      < clock_timestamp() - interval '1 hour'"""


#: This module's declarations (GR #2356): each
#: branch's kind and posture, stated once here;
#: the composition discovers them, and the
#: reconciler's firing and escalation sets
#: compose from them.
BRANCHES = (
    Branch("claim-check-red", _CLAIM_CHECK_RED_BRANCH, FIRED),
    Branch("pr-unarmed", _PR_UNARMED_BRANCH, FIRED),
)
