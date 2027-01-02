from __future__ import annotations

"""- **The area wake (GR #3145)** — the state
  schema's own notice, given its consumer. State's
  writes on the editable areas fire ``gameright_state``
  (GR #3072; statement 112) with a key payload naming
  the area alone; until this build the notice stood
  as travel with no consumer on it. The area wake is
  a worker seated on one area: it wakes on that
  area's editable-state change, and its cycle's
  packet carries the area's account read whole at
  the asking and the area composed at the asking —
  the finding that landed is already in the woken
  work's packet, no message in between.

  The seating stands in the consumer's own
  configuration (the SQL Design desk's verdict on
  GR #3145, form (b)): a seating is the deployment's
  seating act, whose record already stands in the
  layer; no subscription record stands in State for
  it, and ``state.notices`` is the travel's record.
  The deployment carries which consumers stand, by
  launch; the consumer is constructed with the one
  area it stands for.

  The notice is only the trigger, and the payload
  only a key: a burst naming the consumer's area
  composes ONE packet, however many firings it
  carries — the re-read at the asking is the
  currency check, and per-firing packets would
  carry stale duplicates of the same standing
  account. A firing naming another area, or no
  area, is heard and passed over, and named on the
  result: the scoped area's account stands
  unchanged by it, and no read is spent on it.
  Missed wakes are detectable in the family's
  standing form: ``state.notices`` carries every
  firing, and the re-read at the asking answers
  for the standing state, not for a replay.

  The read faces are handed in at construction:
  this package requires only gameright-core and
  imports nothing of gameright-doc — the
  deployment's runner composes the two
  (``stateareas.read_area``, the account read
  whole; ``stateview.read_area_view``, the area
  composed at the asking), as the estate's runners
  compose their consumers. A unit double stands in
  the same place in the consumer's specimens.
"""
from .notices import STATE, WakeReread
from .results import AreaWakeResult


class AreaWakeConsumer(WakeReread):
    """The area wake's cycle: on a state notice
    naming the seated area, compose the packet —
    the account read whole and the composed area
    view, both at the asking.

    The read faces are handed in at construction,
    in gameright-doc's ``designdb`` forms:
    ``read_area`` (one area's account — called with
    the acting connection and the slug) and
    ``read_area_view`` (one area composed — the
    same call form). Each read answers as it
    stands: an account that does not stand reads
    as the read's own answer, carried in the
    packet as read, never composed here.
    """

    CHANNELS = (STATE,)

    CONNECTION_NAME = "consumer-area-wake"

    def __init__(self, listener_db, db, *, area,
                 read_area, read_area_view, connect=None):
        super().__init__(listener_db, db, connect=connect)
        self._area = area
        self._read_area = read_area
        self._read_area_view = read_area_view

    def _act(self, notices, dead):
        result = AreaWakeResult(
            area=self._area, dead_letters=list(dead))
        firings = 0
        for notice in notices:
            named = notice.payload.get("area")
            if named == self._area:
                firings += 1
            elif named:
                result.passed_over.append(named)
            else:
                result.passed_over.append("no area named")
        if firings:
            result.packets.append({
                "area": self._area,
                "firings": firings,
                "account": self._read_area(self.db, self._area),
                "view": self._read_area_view(self.db, self._area),
            })
        return result
