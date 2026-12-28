from __future__ import annotations
from datetime import timedelta
from .conditions_declare import FIRED, Branch


# The managed hold's standing picture (GR #2245): a
# seat stopped on a flag stands held, and the hold is
# a state on the projection for as long as it stands
# — not only the stop's wake, which fires once in the
# stop's act and can be disposed or missed. The stop's
# own wake (the flag stop's write, routed to main)
# carries the act; this branch carries the standing:
# an uncleared flag stop on a worker standing open
# pictures here until its clearance lands, with the
# species, the act the flag blocked, and the tree in
# the ground, and the stop's moment as its since.
# The course-silence branches exclude a flag-stopped
# seat by design — a named wait explains its quiet —
# and this branch is where that quiet is pictured
# instead. The hold's release is the clearance's
# landing (the flag-clearance wake) and the seat's
# resumption, read on standing_flag_stops' state;
# this branch stands down the moment the clearance
# stamps, cleared_at carrying the row out of it.
_HOLD_BRANCH = """SELECT 'seat-held', 'workers', w.id, w.name,
       'the seat ' || w.name || ' stands held on a flag'
       || ' (' || f.species || '): the act it blocked — '
       || f.act || '; its tree ' || f.tree
       || ' — the hold stands until its clearance lands'
       || ' (GR #2245)',
       f.stopped_at
FROM flag_stops f
JOIN workers w ON w.id = f.worker_id
WHERE f.cleared_at IS NULL
  AND w.standing = 'open'"""


#: This module's declaration (GR #2356): the
#: hold's kind and posture, stated once here; the
#: composition in conditions_sql discovers it, and
#: the reconciler's firing and escalation sets
#: compose from it — the escalation's lead-in is
#: zero, the since being the stop itself (GR
#: #2254).
BRANCHES = (
    Branch("seat-held", _HOLD_BRANCH, FIRED,
           escalate_lead=timedelta(0)),
)
