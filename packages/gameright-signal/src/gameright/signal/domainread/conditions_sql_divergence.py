from __future__ import annotations
from .conditions_declare import FIRED, Branch


#: The bound, declared once, in this branch's own
#: terms (GR #3148; the SQL Design desk's gate
#: item 1, verdicted on the card: the bound stands
#: as the branch's own declared constant, in its
#: module — it is part of the condition's
#: definition, and restating it is a code act with
#: a landing record, never data churn). One hour:
#: the family's standing hour, the span the house
#: already prices as a standing outliving the
#: working stretch that should have answered it
#: (wake-undisposed's hour, open-course-silence's
#: hour). A divergence is a disagreement between
#: State's account of a standing and the record
#: that standing answers to; its cure is a desk
#: act in the ordinary course — the account
#: rewritten in the same course that moved the
#: design, the step recorded by the course that
#: owed it — and the hour prices that course's own
#: span to land the cure. What stands past the
#: hour has no cure in flight: it is orphaned, and
#: the route's charge is its summons. The presence
#: branch's thirty minutes prices a live feed's
#: freshness, a different species; it is not this
#: bound's company.
_BOUND = "1 hour"


# The State-derived standing (GR #3148, Course 5's
# fourth build, filed by GR #3073's evaluation):
# State's derived standings feed no condition, and
# a disagreement inside them wakes no one — the
# domain layer's standings stand pictured whole in
# standing_conditions, while State's two divergence
# derivations (GR #3071's family: the area grain,
# where State's account of an area and Design's
# record of it disagree in the typed facts; the
# step grain, statement 121's comparison of a
# job's stated routing against the worker record)
# stand read only at the asking, by a reader who
# happens by. This branch family is the State
# species' standing form: two arms, one kind, over
# the derivations read in place — the same
# database, schemas beside each other, nothing
# crossed and nothing copied (the SQL Design
# desk's gate item 2, verdicted on the card: the
# boundary governs populations, not reads; a
# second statement of State's standings in this
# layer would be the ferry's species). The
# pictured row carries the condition's name, the
# derivation's key, and the ground stated in words
# at the asking, in standing_conditions' standing
# form; the estate's condition route does the
# waking — the kind stands in its routed set by
# this course's declaration, its area instances
# deriving their desk through the routes join and
# its worker instances through the standing
# workers read, in the route's own forms.
#
# The bound prices the divergence's opening, and
# each arm dates its opening from the moment its
# own derivation states:
#
# - the area arm: the moment the second side of
#   the disagreement landed — the design move's
#   stamp (the code-map row's version moment, or
#   the statement's moment where the move is a
#   statement's) where design moved after the
#   account, the account's last-write stamp where
#   an account stands against a row already
#   retired — the later of the two sides' stamps,
#   which is when the two records first stood in
#   disagreement. One row stands per (area, kind):
#   the instance is the area's standing
#   disagreement of that kind, its since the
#   earliest opening among its rows, so a design
#   that keeps moving extends the one standing
#   rather than picturing a row per move.
# - the step arm: the derivation states no moment
#   of its own, so the arm dates the standing from
#   the worker record's own standing moment —
#   lower(sys_period), the dating two standing
#   branches already read for a worker row (the
#   never-stood leg's bound, the deskless worker's
#   since): the record as it stands has stood in
#   this form since that moment, and the
#   divergence is a property of the record as it
#   stands. A restated record re-dates its
#   standing, stated here so the grain is read as
#   it is. The arm pictures only the
#   required-step-unrecorded kind: it is the one
#   kind the derivation itself states as a defect
#   ("the job is not complete without it, and its
#   standing is defective", statement 121). The
#   expected-step-unrecorded kind the derivation
#   states as a deviation stated, not a defect,
#   and step-unstated-by-routing as neither — a
#   standing condition picturing them would wake
#   a desk on standings the derivation's own
#   ground clears, spending the wake's one asset,
#   that it is worth waking for. One row stands
#   per worker, its ground naming every required
#   step the record lacks.
#
# The posture is fired, in the routed kinds' own
# company (open-course-silence, pr-red-standing):
# the kind's response is a charge issued on its
# standing — the condition route's delivery to
# the desk that owns the work — not a picture a
# reader happens on and not a correction the
# pass makes itself.
_AREA_DIVERGENCE_BRANCH = """SELECT 'state-divergence-standing', 'area_divergences',
       c.id, d.slug,
       'the area ' || d.slug || '''s account stands '
       || 'unreconciled with the design record past '
       || 'the branch''s bound (one hour): '
       || d.ground
       || CASE WHEN d.moves > 1
               THEN ' ' || d.moves::text || ' design '
                    'moves stand past the account''s '
                    'last write.'
               ELSE '' END
       || ' The divergence opened at '
       || d.opened_at::text
       || '; its door is '
       || COALESCE(door.door,
                   'unnamed — no door stands for its '
                   'system')
       || ' (GR #3148)',
       d.opened_at
FROM (
    SELECT slug, kind,
           (array_agg(ground ORDER BY opened))[1]
               AS ground,
           min(opened) AS opened_at,
           count(*) AS moves
    FROM (
        SELECT slug, kind, ground,
               GREATEST(
                   COALESCE(statement_at, row_at),
                   account_at) AS opened
        FROM state.area_divergences
    ) rows_
    GROUP BY slug, kind
) d
JOIN design.current_codemap_rows c ON c.slug = d.slug
LEFT JOIN LATERAL (
    SELECT ds.door
    FROM design.routes_door_systems ds
    WHERE ds.system = split_part(c.system, ' — ', 1)
    ORDER BY ds.ordinal, ds.door
    LIMIT 1
) door ON TRUE
WHERE d.opened_at
    < clock_timestamp() - interval '""" + _BOUND + """'"""


_STEP_DIVERGENCE_BRANCH = """SELECT 'state-divergence-standing', 'workers',
       w.id, w.name,
       'the worker ' || w.name || '''s record stands '
       || 'against its stated routing ' || d.routing
       || ' past the branch''s bound (one hour): the '
       || 'required step'
       || CASE WHEN d.missing = 1 THEN '' ELSE 's' END
       || ' ' || d.units || ' stand'
       || CASE WHEN d.missing = 1 THEN 's' ELSE '' END
       || ' unrecorded — the routing states them '
       || 'required, and the job is not complete '
       || 'without them (statement 121); the record '
       || 'states its steps as '
       || COALESCE(NULLIF(d.actual_steps, ''),
                   'no steps')
       || ' and has stood in this form since '
       || lower(w.sys_period)::text
       || ' (GR #3148)',
       lower(w.sys_period)
FROM (
    SELECT worker_id, routing,
           string_agg(unit, ', ' ORDER BY ordinal)
               AS units,
           count(*) AS missing,
           max(actual_steps) AS actual_steps
    FROM state.step_divergences
    WHERE kind = 'required-step-unrecorded'
    GROUP BY worker_id, routing
) d
JOIN workers w ON w.id = d.worker_id
WHERE lower(w.sys_period)
    < clock_timestamp() - interval '""" + _BOUND + """'"""


#: This module's declarations (GR #2356): the
#: State-derived standing's kind and posture,
#: stated once here, for the conditions
#: composition to discover from the declaration
#: itself; the condition route's routed set
#: carries the kind by this course's
#: declaration (GR #3148).
BRANCHES = (
    Branch("state-divergence-standing",
           _AREA_DIVERGENCE_BRANCH
           + "\nUNION ALL\n"
           + _STEP_DIVERGENCE_BRANCH,
           FIRED),
)
