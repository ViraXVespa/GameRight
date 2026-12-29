from __future__ import annotations
from .conditions_declare import FIRED, Branch


#: The standing record's own completeness, minded
#: (GR #2583): a pull request's standing record can
#: stand without its opened_at — the check write's
#: ensure stands a bare row (repository, number) so
#: a check fact has a row to land on, and its
#: delivery carries no opening moment; the PR
#: delivery's upsert fills the moment when it lands,
#: so the undated span is ordinarily the delivery
#: race's seconds. Where the PR delivery is lost —
#: the serve's dark windows are the standing
#: species — the bare row stands undated until the
#: catch-up's undated heal (GR #1917) re-fetches the
#: number, and that heal is silent: PR #2581's row
#: stood undated for the span of an hour, and the
#: first surface to name it was a downstream
#: consumer's refusal (the status packet's window
#: read, which cannot count a repo whose standing
#: record lacks the moment). This branch is the
#: layer naming its own malformed record, in the
#: cycle that finds it: FIRED, with no escalation
#: lead — the instance's consumer is the owning
#: desk's uptake through the wake, and the heal
#: itself is standing machinery the wake's reader
#: checks, not a decision forced on the Author.


#: A standing pull_requests row with no opened_at,
#: pictured once the row's own earliest standing
#: fact — its first check fact's moment, or the
#: record's own updated_at where it carries no
#: checks, or the row's standing moment in the
#: layer where it carries neither — stands thirty
#: minutes past. The bound is priced against the
#: three spans that can legitimately leave a row
#: undated: the delivery race (seconds), a dark
#: window (minutes), and the catch-up's cadence
#: (ten minutes, the heal's own pass). A row still
#: undated thirty minutes past its first fact has
#: outlived all three — what stands is a lost
#: delivery, and the layer names it here rather
#: than leaving the naming to a downstream
#: refusal. `since` is that earliest standing
#: fact: the moment the record began standing
#: in the form that lacks its opening.
_PR_UNDATED_BRANCH = """SELECT 'pr-undated', 'pull_requests',
       m.pr_id,
       m.owner || '/' || m.name || '#' || m.number::text,
       'the pull request''s standing record carries '
       || 'no opened_at — its earliest standing fact '
       || 'dates to ' || m.first_fact::text
       || ', past the thirty minutes a lost '
       || 'pull-request delivery and the catch-up''s '
       || 'heal both run inside: while the record '
       || 'stands undated the window reads of its '
       || 'repo cannot count it, and the naming is '
       || 'the layer''s own, not a downstream '
       || 'refusal''s (GR #2583)',
       m.first_fact
FROM (
    SELECT p.id AS pr_id, p.number,
           r.owner AS owner, r.name AS name,
           COALESCE(
               (SELECT min(NULLIF(e.value ->> 'updated_at',
                                  '')::timestamptz)
                FROM jsonb_each(p.checks) AS e),
               p.updated_at,
               lower(p.sys_period)) AS first_fact
    FROM pull_requests p
    JOIN repositories r ON r.id = p.repository_id
    WHERE p.opened_at IS NULL
) m
WHERE m.first_fact IS NOT NULL
  AND m.first_fact
      < clock_timestamp() - interval '30 minutes'"""


#: This module's declarations (GR #2356): each
#: branch's kind and posture, stated once here;
#: the composition discovers them, and the
#: reconciler's firing and escalation sets
#: compose from them.
BRANCHES = (
    Branch("pr-undated", _PR_UNDATED_BRANCH, FIRED),
)
