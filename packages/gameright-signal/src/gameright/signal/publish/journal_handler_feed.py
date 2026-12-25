from __future__ import annotations
import time
import urllib.parse
import urllib.request
from .. import privacy, prverdict, statefold
from .receipts import FEED_ENVELOPE, FEED_WINDOW_SECONDS, PAGE_ORIGIN, _claims_answer, _served_event


class JournalHandlerFeed:
    def _feed_events(self, query: dict, served_at: float):
        """The feed's reads (GR #1223): the whole window, or
        one of the staged forms the query names — the newest
        slice, a backfill stage below a seq, or the delta
        after a cursor, with its wait. Every form returns
        (seq, event) pairs inside the same 24-hour window,
        and the journal's head seq as it stands after the
        read. The delta's wait stands on the append signal:
        it returns the moment this endpoint's appends land
        new events past the cursor, or when the wait lapses
        (appends from other processes are found by the
        re-read at the lapse, never lost)."""
        window_start = served_at - FEED_WINDOW_SECONDS

        def head_seq() -> int:
            top = self.__class__._serve.journal.tail(1)
            return top.events[0][0] if top.events else 0

        def in_window(pairs):
            return [(s, ev) for s, ev in pairs
                    if ev.occurred_at >= window_start]

        def param(name):
            values = query.get(name)
            if not values:
                return None
            try:
                return int(values[0])
            except ValueError:
                return None

        from_seq = param("from_seq")
        if from_seq is not None:
            wait = param("wait") or 0
            wait = max(0, min(wait, 30))

            def delta():
                return in_window(
                    self.__class__._serve.journal.read(from_seq=from_seq + 1).events)

            pairs = delta()
            if not pairs and wait:
                snapshot = self.__class__._serve.append_count[0]
                with self.__class__._serve.append_cond:
                    self.__class__._serve.append_cond.wait_for(
                        lambda: self.__class__._serve.append_count[0] != snapshot,
                        timeout=wait)
                pairs = delta()
            return pairs, head_seq()
        before_seq = param("before_seq")
        limit = param("limit")
        if before_seq is not None and limit:
            # The K newest events below the cursor: seqs are
            # the journal's own order, so the K below N stand
            # inside the read from N-K.
            read = self.__class__._serve.journal.read(from_seq=max(1, before_seq - limit))
            pairs = [(s, ev) for s, ev in read.events
                     if s < before_seq][-limit:]
            return in_window(pairs), head_seq()
        if limit:
            read = self.__class__._serve.journal.tail(limit)
            return in_window(read.events), head_seq()
        read = self.__class__._serve.journal.read_window(window_start)
        return list(read.events), head_seq()
