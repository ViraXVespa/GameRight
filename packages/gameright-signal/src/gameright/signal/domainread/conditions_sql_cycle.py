from __future__ import annotations
from .conditions_declare import FIRED, Branch


#: The deployment cycle's bound (GR #2255), in
#: seconds: the cycle's standing cadence is 120
#: (the deployment-update timer), and the longest
#: healthy code-changed run the update log carries
#: is ~240 (three venv installs, the schema step in
#: its bounded form, the restart, the health read).
#: 900 stands at cadence + longest healthy run,
#: doubled: a completion silence past it is a
#: stopped cycle, never a slow one. GR #2210's
#: wedged-but-completing cycles (~660 apart) stay
#: deliberately under it — their watcher is the
#: adoption's bounded form and its standings
#: conditions; this branch watches completion
#: itself, nothing else. The value is this code's
#: own constant, interpolated at import in the
#: adoption branch's form — never a hand-copied
#: copy in the SQL that could drift from it.
_CYCLE_STALE_SECONDS = 900


#: The failing run's bound (GR #2345), in seconds:
#: the same 900 on its own ground. A failed
#: completion is already a finished failure, not a
#: slow success — what the bound waits out is the
#: machinery's own cure: the cycle's retry form
#: re-runs the whole course on the next cycle, and
#: the standing failure runs that cured themselves
#: (GR #2210's lock-timeout species, ~13 minutes
#: from first failure to a clean completion) did
#: so inside it. A run standing past it has
#: outlasted the retry form's cures and names a
#: deployment that completes without advancing.
_CYCLE_FAILING_SECONDS = 900


#: The cycle watching itself (GR #2255, step 5 of
#: GR #2233's course): the deployment cycle's last
#: completion stands as a row the cycle itself
#: writes at every completion, and this branch
#: pictures the row when its moment ages past the
#: bound — a cycle that stops completing derives
#: its condition while it is happening, not at the
#: next human read of its log. Three species stand
#: here: the stamped row aged past the bound, the
#: never-stamped row — no completion recorded
#: while the schema's adoption (the cycle's own
#: terrain, stamped by its schema step) stands
#: older than the bound, the adoption's moment
#: carrying the since — and (GR #2345) the failure
#: run: a cycle that keeps completing-and-failing
#: refreshes the very moment the first species
#: ages, so no aging of the completion can ever
#: picture it; its species ages the run's own
#: clock, the failed_since the cycle's write
#: holds, and pictures the run past its bound.
#: The branch fires through the reconciler's set
#: beside seat-held: a stopped cycle cannot cure
#: itself, so its consumer is main, by wake, once
#: per standing instance — where the adoption
#: branch only pictures, because its cure is the
#: machinery's own next cycle and a stopped cycle
#: has none. The failure run's consumer is main on
#: the same reasoning: the run is the proof that
#: the next cycle is not the cure.
_CYCLE_STALE_BRANCH = """SELECT 'deployment-cycle-stale',
       'deployment_cycle_standings', c.id,
       'deployment cycle',
       'the deployment cycle''s last completion stands at '
       || c.completed_at::text || ' (' || c.result
       || '); no cycle has completed since — the cycle '
       || 'that carries every landing has stopped '
       || 'completing, and this row is its watcher '
       || '(GR #2255)',
       c.completed_at
FROM deployment_cycle_standings c
WHERE c.completed_at < now() - interval '""" + str(_CYCLE_STALE_SECONDS) + """ seconds'
UNION ALL
SELECT 'deployment-cycle-stale',
       'deployment_cycle_standings', 1,
       'deployment cycle',
       'no deployment cycle completion stands recorded; '
       || 'the schema''s last adoption stands at '
       || s.applied_at::text || ' and no cycle has '
       || 'stamped a completion since — the cycle that '
       || 'carries every landing has stopped completing, '
       || 'and this row is its watcher (GR #2255)',
       s.applied_at
FROM schema_standings s
WHERE NOT EXISTS (SELECT 1 FROM deployment_cycle_standings)
  AND s.applied_at < now() - interval '""" + str(_CYCLE_STALE_SECONDS) + """ seconds'"""


_CYCLE_FAILING_BRANCH = """SELECT 'deployment-cycle-failing',
       'deployment_cycle_standings', c.id,
       'deployment cycle',
       'the deployment cycle has stood failing since '
       || c.failed_since::text || ' (its last '
       || 'completion, ' || c.completed_at::text
       || ', stands ' || c.result || '); the cycle '
       || 'completes and fails in place, and each '
       || 'failure refreshes the completion the '
       || 'stale species ages — this run is that '
       || 'watcher''s blind spot, and this row is '
       || 'its watcher (GR #2345)',
       c.failed_since
FROM deployment_cycle_standings c
WHERE c.result = 'failed'
  AND c.failed_since < now() - interval '""" + str(_CYCLE_FAILING_SECONDS) + """ seconds'"""


#: This module's declarations (GR #2356): each
#: kind's branch and posture, stated once here;
#: the composition in conditions_sql discovers
#: them, and the reconciler's firing set composes
#: from them.
BRANCHES = (
    Branch("deployment-cycle-stale", _CYCLE_STALE_BRANCH,
           FIRED),
    Branch("deployment-cycle-failing",
           _CYCLE_FAILING_BRANCH, FIRED),
)
