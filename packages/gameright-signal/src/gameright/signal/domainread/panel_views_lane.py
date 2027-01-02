from __future__ import annotations


#: The lane report's derivation (GR #2861): one row
#: per card in a parent card's emergency lane,
#: carrying the three standings the lane progress
#: report states — the card's own standing, its
#: worker's last movement, and its carrying pull
#: request — from the layer's records alone, so the
#: report is a read of this view in seconds, not an
#: agent's composition over board calls.
#:
#: The population, in the layer's own terms: a card
#: stands in a parent's lane where the layer's
#: issues carry it as the parent's child
#: (``parent_id``, the sub-issue relation as the
#: ingress landed it) and the emergency mark stands
#: on it — the Priority field standing at
#: ``critical`` on the card's field record (GR
#: #3187; the mark the Author's ruling of 2026-12-29
#: places on a Monitor defect in the emergency
#: lane, carried by the field since the labels'
#: retirement began). No list
#: of numbers stands here: the membership is the
#: record's, and a card the record does not mark
#: or does not parent does not stand in the lane
#: this view states, whatever a desk's charge says
#: of it — the silence is the filing, in the
#: standing form (GR #2870's card carries the
#: parentage the layer dropped for two of the
#: lane's own).
#:
#: The worker is the card's standing worker: the
#: worker of its latest work record, else its
#: claimer — the two hands the record ever names
#: on a card. The last movement is that worker's
#: own, read from ``standing_worker_movements``
#: (GR #2857's derivation: the movement time is the
#: session record's, derived by the Monitor, not
#: re-derived here). A card no worker stands on
#: carries neither name nor movement: the row
#: states the absence as nulls, and the read
#: renders it as the absence it is, never as a
#: fabricated holder.
#:
#: The carrying pull request is the latest
#: verification entry's PR — the landing's own
#: record (GR #1579), and the only card-to-PR link
#: the layer carries: a Job's record names an
#: issue or a pull request, never both, by its own
#: constraint, so no work record links a card to
#: its PR. A card whose landing wrote no
#: verification entry — the batch landing's form,
#: GR #2869's card — carries no PR here, and its
#: check standing cannot be stated from the
#: layer; the row states that as nulls in the
#: same named-absence form. The check
#: standing itself is no part of this view: it is
#: the verdict composition's judgement over the
#: PR row's checks (``domainread.verdict``), and
#: the read composes it once per distinct PR, so
#: the report and pr-verify judge a head by the
#: one rule.
#:
#: No state stands on the base tables for this
#: read; the view is the derivation's only home,
#: as standing_surface_activity is for the
#: footprint.
_PANEL_VIEW_PART_7 = (
    (
        "standing_lane_cards",
        """CREATE OR REPLACE VIEW standing_lane_cards AS
WITH lane_cards AS (
    SELECT child.id AS issue_id, child.parent_id
    FROM issues child
    WHERE child.parent_id IS NOT NULL
      AND EXISTS (
          SELECT 1 FROM issue_field_values f
          WHERE f.issue_id = child.id
            AND f.field = 'Priority'
            AND f.value = 'critical')
),
standing_worker AS (
    SELECT lc.issue_id,
           COALESCE(latest.worker_id,
                    child.claimed_by) AS worker_id
    FROM lane_cards lc
    JOIN issues child ON child.id = lc.issue_id
    LEFT JOIN LATERAL (
        SELECT j.worker_id FROM work_records j
        WHERE j.issue_id = lc.issue_id
        ORDER BY j.started_at DESC, j.id DESC
        LIMIT 1
    ) latest ON true
),
carrying_pr AS (
    SELECT lc.issue_id,
           latest.pull_request_id
    FROM lane_cards lc
    LEFT JOIN LATERAL (
        SELECT v.pull_request_id
        FROM issue_verifications v
        WHERE v.issue_id = lc.issue_id
        ORDER BY v.entered_at DESC, v.id DESC
        LIMIT 1
    ) latest ON true
)
SELECT prepo.owner AS parent_repo_owner,
       prepo.name AS parent_repo_name,
       parent.number AS parent_number,
       crepo.owner AS repo_owner,
       crepo.name AS repo_name,
       child.number, child.title, child.state,
       w.name AS worker_name,
       mv.last_movement,
       prrepo.owner AS pr_repo_owner,
       prrepo.name AS pr_repo_name,
       pr.number AS pr_number, pr.state AS pr_state
FROM lane_cards lc
JOIN issues child ON child.id = lc.issue_id
JOIN issues parent ON parent.id = lc.parent_id
JOIN repositories crepo ON crepo.id = child.repository_id
JOIN repositories prepo ON prepo.id = parent.repository_id
JOIN standing_worker sw ON sw.issue_id = lc.issue_id
LEFT JOIN workers w ON w.id = sw.worker_id
LEFT JOIN standing_worker_movements mv
  ON mv.worker_id = sw.worker_id
JOIN carrying_pr cp ON cp.issue_id = lc.issue_id
LEFT JOIN pull_requests pr ON pr.id = cp.pull_request_id
LEFT JOIN repositories prrepo
  ON prrepo.id = pr.repository_id""",
    ),
)
