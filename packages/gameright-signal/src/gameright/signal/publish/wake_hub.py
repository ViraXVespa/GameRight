"""The page's wake hub (GR #2687).

The serve's half of the page's wake leg: a fan-out
standing between the presentation refresher's cycle
and the pages holding the push channel open (the
``/wake`` route, an SSE feed). The refresher's ear
already LISTENs on the layer's presentation channel —
the notice wakes the serve, the refresh lands, and a
refresh that completes whole publishes its generation
here; the hub hands the wake to every subscriber, and
the page re-reads current state in its standing
conditional form. No second ear stands in the serve:
a listener waking the page on the raw notice would
race the refresh — the notice fires at the write's
commit, the composition lands after, and a page woken
then re-reads a generation that has not moved and is
answered 304, with nothing left to wake it when the
composition lands.

A wake is idempotent — it names a generation, and the
newest is the only one a lagging page needs — so a
subscriber's queue holds one wake: a publish against
a full queue replaces the queued wake with the newer
one. The hub holds no record beyond its subscribers
and the last woken generation, which a subscriber is
handed at its stand, so a page connecting after a
movement starts from the standing generation and its
first conditional re-read settles it.
"""

from __future__ import annotations

import queue
import threading


class WakeHub:
    """The wake fan-out: subscribers, and the last
    generation woken."""

    def __init__(self):
        self._lock = threading.Lock()
        self._subscribers: set[queue.Queue] = set()
        self._generation: int | None = None

    def subscribe(self) -> queue.Queue:
        """Stand one subscriber: its wake queue, holding
        the standing generation already where one has
        been woken."""
        wakes: queue.Queue = queue.Queue(maxsize=1)
        with self._lock:
            self._subscribers.add(wakes)
            generation = self._generation
        if generation is not None:
            wakes.put(generation)
        return wakes

    def unsubscribe(self, wakes: queue.Queue) -> None:
        with self._lock:
            self._subscribers.discard(wakes)

    def publish(self, generation: int) -> None:
        """Wake every subscriber with the generation a
        completed refresh landed. A subscriber whose
        wake already stands takes the newer one in its
        place — wakes coalesce, the newest being the
        only one a lagging page needs."""
        with self._lock:
            self._generation = generation
            subscribers = list(self._subscribers)
        for wakes in subscribers:
            try:
                wakes.put_nowait(generation)
            except queue.Full:
                try:
                    wakes.get_nowait()
                except queue.Empty:
                    pass
                try:
                    wakes.put_nowait(generation)
                except queue.Full:
                    pass

    @property
    def generation(self) -> int | None:
        """The last generation woken, or None where no
        refresh has completed since the serve stood."""
        with self._lock:
            return self._generation

    @property
    def subscriber_count(self) -> int:
        with self._lock:
            return len(self._subscribers)
