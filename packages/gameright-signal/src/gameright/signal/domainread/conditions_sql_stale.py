from __future__ import annotations
from .conditions_declare import FIRED, Branch


#: The red leg judges standing facts alone
#: (GR #2923): a completed fact is displaced —
#: and counts toward no red — where a successor
#: fact of the same name on the same head stands,
#: a fact that started after its completion.
#: The record carries every suite's run (the fold
#: keeps one standing run per name per suite), so
#: a re-run's generation stands beside the run it
#: succeeded; the branch's red is the standing
#: runs', not the record's whole history. Runs
#: that started before the other's completion are
#: concurrent, not successive, and displace
#: nothing. The expansion marks each fact with
#: its displacement beside it, and the red
#: filters read the mark; settled and movement
#: accounting stand as they stood.
_STALE_COURSE_BRANCH = """SELECT 'stale-course', 'pull_requests', pr.id,
       r.owner || '/' || r.name || '#' || pr.number,
       CASE
           WHEN agg.red_count > 0 THEN
               'the pull request stands open; its checks '
               || 'stand settled on its head with '
               || agg.red_names
               || ' standing unsettled, and no movement '
               || 'since ' || agg.last_movement::text
           ELSE
               'the pull request stands open; its base '
               || 'landed (' || land.landing_key
               || ' merged at ' || land.landing_at::text
               || ') after its checks settled on its '
               || 'head, and the child stands '
               || 'unreconciled against the new base, '
               || 'unmoved since ' || pr.updated_at::text
       END,
       CASE WHEN agg.red_count > 0 THEN agg.last_movement
            ELSE pr.updated_at END
FROM pull_requests pr
JOIN repositories r ON r.id = pr.repository_id
JOIN LATERAL (
    SELECT
        count(*) FILTER (
            WHERE f.value ->> 'head_sha' = pr.head)
            AS head_count,
        count(*) FILTER (
            WHERE f.value ->> 'head_sha' = pr.head
              AND f.value ->> 'state' <> 'completed')
            AS unsettled_count,
        count(*) FILTER (
            WHERE f.value ->> 'head_sha' = pr.head
              AND f.value ->> 'state' = 'completed'
              AND f.value ->> 'conclusion' NOT IN
                  ('success', 'skipped', 'neutral')
              AND NOT f.displaced)
            AS red_count,
        string_agg(
            n.key || ' (' || (f.value ->> 'conclusion')
            || ')', ', ' ORDER BY n.key) FILTER (
            WHERE f.value ->> 'head_sha' = pr.head
              AND f.value ->> 'state' = 'completed'
              AND f.value ->> 'conclusion' NOT IN
                  ('success', 'skipped', 'neutral')
              AND NOT f.displaced)
            AS red_names,
        max(NULLIF(f.value ->> 'updated_at', '')
            ::timestamptz) FILTER (
            WHERE f.value ->> 'head_sha' = pr.head)
            AS last_movement
    FROM jsonb_each(pr.checks) AS n
    CROSS JOIN LATERAL (
        SELECT f.key, f.value,
               EXISTS (
                   SELECT 1
                   FROM jsonb_each(
                       CASE WHEN jsonb_typeof(n.value)
                                     = 'object'
                                 AND n.value ? 'state'
                            THEN jsonb_build_object(
                                '', n.value)
                            ELSE n.value END) AS g
                   WHERE g.key <> f.key
                     AND COALESCE(g.value ->> 'head_sha',
                                  '')
                         = COALESCE(f.value
                                    ->> 'head_sha', '')
                     AND NULLIF(g.value ->> 'started_at',
                                '')::timestamptz
                         > NULLIF(f.value
                                   ->> 'updated_at', '')
                            ::timestamptz
               ) AS displaced
        FROM jsonb_each(
            CASE WHEN jsonb_typeof(n.value) = 'object'
                      AND n.value ? 'state'
                 THEN jsonb_build_object('', n.value)
                 ELSE n.value END) AS f
    ) f
) agg ON true
LEFT JOIN LATERAL (
    SELECT r2.owner || '/' || r2.name || '#'
           || m.number AS landing_key,
           m.merged_at AS landing_at
    FROM pull_requests m
    JOIN repositories r2 ON r2.id = m.repository_id
    WHERE m.repository_id = pr.repository_id
      AND m.id <> pr.id
      AND m.merged_at IS NOT NULL
      AND m.merged_at > agg.last_movement
    ORDER BY m.merged_at
    LIMIT 1
) land ON true
WHERE pr.state = 'open' AND pr.head <> ''
  AND agg.head_count > 0 AND agg.unsettled_count = 0
  AND (
      (agg.red_count > 0
       AND agg.last_movement
           < clock_timestamp() - interval '30 minutes')
      OR
      (agg.red_count = 0
       AND land.landing_at IS NOT NULL
       AND pr.updated_at > agg.last_movement
       AND pr.updated_at
           < clock_timestamp() - interval '30 minutes')
  )"""


#: This module's declaration (GR #2356): the stale
#: course's kind and posture, stated once here; the
#: composition in conditions_sql discovers it, and
#: the reconciler's firing set composes from it.
BRANCHES = (
    Branch("stale-course", _STALE_COURSE_BRANCH, FIRED),
)
