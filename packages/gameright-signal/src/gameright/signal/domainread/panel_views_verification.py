from __future__ import annotations


_PANEL_VIEW_PART_4 = (
    (
        # The verification pools (GR #1579, slice 2):
        # the sort as a derivation over the standing
        # labels. One membership row per (issue, pool)
        # for each issue standing in-verification —
        # the pools' working set: verified is closed
        # in the standings derivation, returned is
        # back with the work (the assignment slice's
        # ground), partially-verified stands on its
        # remainder and re-enters on its next
        # landing's entry. The pool is read from the
        # issue's standing labels (issue_labels, as
        # the platform's ingress mirrors them): the
        # verify: family names the method — human,
        # agent, programmatic. Membership is a
        # relation, not an attribute: an issue
        # carrying two method labels stands in both
        # pools, no precedence invented. An issue
        # carrying none stands under pool 'unsorted'
        # — the absence pictured, never defaulted
        # into a method its labels did not name.
        # Derived at the asking, never stored, as
        # every derivation in this layer stands. The
        # sweeps (slice 3) consume this view by door;
        # the triage-mistake record calibrates it.
        # The view stands in its own part, beside the
        # standings view's part as the conditions'
        # verification branch stands in its own
        # module: the work part carries the standings,
        # this part the pools derived over them.
        "standing_verification_pools",
        """CREATE OR REPLACE VIEW standing_verification_pools AS
SELECT s.issue_id, s.repository_id, s.number,
       s.entry_id, m.pool, s.entered_at
FROM standing_issue_verifications s
JOIN LATERAL (
    SELECT substr(l.label, 8) AS pool
    FROM issue_labels l
    WHERE l.issue_id = s.issue_id
      AND l.label IN ('verify:human', 'verify:agent',
                      'verify:programmatic')
    UNION ALL
    SELECT 'unsorted'
    WHERE NOT EXISTS (
        SELECT 1 FROM issue_labels l2
        WHERE l2.issue_id = s.issue_id
          AND l2.label IN ('verify:human', 'verify:agent',
                           'verify:programmatic'))
) m ON true
WHERE s.standing = 'in-verification'""",
    ),
)
