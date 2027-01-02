from __future__ import annotations

"""- **The course wake (GR #3147)** — the working
  state's own notice, given its consumer. The
  working state's writes fire ``gameright_course``
  (GR #3147; statement 112) in the write faces
  themselves, through the state schema's one
  recording function, on the plan-advancing
  transitions — a course created, an item created,
  an item's standing changed, the closure — with a
  key payload naming the course alone, and at a
  closure the successor's key beside it. Until this
  build the notice stood as travel with no consumer
  on it. The course wake is a worker seated on one
  course: it wakes on that course's transitions,
  and its cycle's packet carries the course's list
  composed at the asking — the successor step wakes
  with the course's standing whole in its packet,
  no message in between.

  The seating stands in the consumer's own
  configuration (the form GR #3145's verdict
  settled for the area wake): a seating is the
  deployment's seating act, whose record already
  stands in the layer; no subscription record
  stands in State for it, and ``state.notices`` is
  the travel's record. The deployment carries
  which consumers stand, by launch; the consumer
  is constructed with the one course it stands
  for.

  The notice is only the trigger, and the payload
  only keys: a burst naming the consumer's course
  composes ONE packet per course it names, however
  many firings it carries — the re-read at the
  asking is the currency check, and per-firing
  packets would carry stale duplicates of the same
  standing list. The closure firing is the one
  exception in the family's payload discipline,
  and the consumer answers it in kind: seated on
  the closing course, its packet's subject is the
  successor — the closing course's rows retire in
  the closure act, so the list composed at the
  asking is the successor's, the carried items
  written under it in that same act standing in
  the read as rows (GR #3070's invariant), not as
  a message about rows. A closure naming the
  consumer's course as its successor names the
  consumer's course as surely as a firing on it
  does. A firing naming another course — and
  naming this course as no successor — is heard
  and passed over, and named on the result: the
  seated course's standing is unchanged by it, and
  no read is spent on it. A packet whose course
  stands retired at the asking (a closure with no
  successor standing) carries the read's own
  answer — no list stands — stated as it stands,
  never composed here. Missed wakes are detectable
  in the family's standing form: ``state.notices``
  carries every firing, and the re-read at the
  asking answers for the standing state, not for
  a replay.

  The read face is handed in at construction:
  this package requires only gameright-core and
  imports nothing of gameright-doc — the
  deployment's runner composes the two
  (``stateworking.read_course``, the course's list
  composed at the asking), as the estate's runners
  compose their consumers. A unit double stands in
  the same place in the consumer's specimens.
"""
from .notices import COURSE, WakeReread
from .results import CourseWakeResult


class CourseWakeConsumer(WakeReread):
    """The course wake's cycle: on a course notice
    naming the seated course, compose the packet —
    the course's list composed at the asking, read
    through the handed-in face.

    The read face is handed in at construction, in
    gameright-doc's ``designdb`` form:
    ``read_course`` (one course composed — called
    with the acting connection and the key). The
    read answers as it stands: a course that does
    not stand reads as the read's own answer (None),
    carried in the packet as read, never composed
    here.
    """

    CHANNELS = (COURSE,)

    CONNECTION_NAME = "consumer-course-wake"

    def __init__(self, listener_db, db, *, course,
                 read_course, connect=None):
        super().__init__(listener_db, db, connect=connect)
        self._course = course
        self._read_course = read_course

    def _act(self, notices, dead):
        result = CourseWakeResult(
            course=self._course, dead_letters=list(dead))
        # The packet's subjects, in first-named
        # order: each with its burst's firings
        # counted, and the course whose closure
        # named it, where a closure did.
        targets: dict = {}
        for notice in notices:
            named = notice.payload.get("course")
            successor = notice.payload.get("successor")
            if named == self._course and successor:
                # The closure firing: the seated
                # course retires in the act, and the
                # wake's target is its successor.
                target = targets.setdefault(
                    successor, {"firings": 0, "closed": None})
                target["firings"] += 1
                target["closed"] = named
            elif named == self._course or (
                    successor and successor == self._course):
                target = targets.setdefault(
                    self._course, {"firings": 0, "closed": None})
                target["firings"] += 1
            elif named:
                result.passed_over.append(named)
            else:
                result.passed_over.append("no course named")
        for key, target in targets.items():
            result.packets.append({
                "course": key,
                "firings": target["firings"],
                "closed": target["closed"],
                "standing": self._read_course(self.db, key),
            })
        return result
