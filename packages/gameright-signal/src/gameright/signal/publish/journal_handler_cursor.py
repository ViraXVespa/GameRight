from __future__ import annotations
from .. import privacy, prverdict, statefold
from .receipts import FEED_WINDOW_SECONDS


class JournalHandlerCursor:
    def _state_from_seq(self, query, served_at, window_start, samples_floor, param, from_seq):
        wait = param("wait") or 0
        wait = max(0, min(wait, 30))
        if wait and self.__class__._serve.head_seq() <= from_seq:
            snapshot = self.__class__._serve.append_count[0]
            with self.__class__._serve.append_cond:
                self.__class__._serve.append_cond.wait_for(
                    lambda: self.__class__._serve.append_count[0] != snapshot,
                    timeout=wait)
        if self.__class__._serve.view_backed:
            # The view's snapshot serves the whole
            # answer the same way: the record and the
            # head it stands at are one statement's
            # read, and the transients are read below
            # that head.
            head, record = self.__class__._serve.view_head_record(served_at)
            first_seq = self.__class__._serve.journal.state_window_first_seq(
                window_start)
            if from_seq > head or (
                    first_seq is not None and
                    from_seq < first_seq - 1):
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head,
                    "reset": True,
                    "from": from_seq,
                    "to": head,
                    "state": record,
                }
            old = self.__class__._serve.view_cursor_record(from_seq, served_at)
            subjects, removals = statefold.diff_records(
                old, record)
            read = self.__class__._serve.journal.read(from_seq=from_seq + 1)
            transients = [statefold.served_event(ev, seq)
                          for seq, ev in read.events
                          if ev.occurred_at >= window_start
                          and seq <= head]
            transients.sort(key=lambda e: (
                statefold.ts_ms(e.get("occurred_at")),
                e.get("seq") or 0))
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": head,
                "patch": True,
                "from": from_seq,
                "to": head,
                "subjects": subjects,
                "removals": removals,
                "figures": record["figures"],
                "counts": record["counts"],
                "series": record["series"],
                "windowEvents": record["windowEvents"],
                "journal": record["journal"],
                "transients": transients,
            }
        # One window read serves the whole answer — the
        # record, the reset test and the transients all
        # stand on the same read, so no transient can
        # ride past the head the record stands at.
        pairs = self.__class__._serve.window_pairs(served_at)
        head = self.__class__._serve.head_seq()
        record = self.__class__._serve.head_record(pairs, head, served_at)
        first_seq = pairs[0][0] if pairs else None
        if from_seq > head or (
                first_seq is not None and
                from_seq < first_seq - 1):
            # A cursor the host cannot honor: the patch
            # would be computed against a fold the reader
            # never stood on. The answer is a fresh full
            # record under reset, never a wrong patch.
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": head,
                "reset": True,
                "from": from_seq,
                "to": head,
                "state": record,
            }
        old = self.__class__._serve.cursor_record(pairs, from_seq, served_at)
        subjects, removals = statefold.diff_records(old, record)
        transients = [statefold.served_event(ev, seq)
                      for seq, ev in pairs
                      if seq > from_seq]
        transients.sort(key=lambda e: (
            statefold.ts_ms(e.get("occurred_at")),
            e.get("seq") or 0))
        return {
            "envelope": statefold.STATE_ENVELOPE,
            "served_at": served_at,
            "latest": head,
            "patch": True,
            "from": from_seq,
            "to": head,
            "subjects": subjects,
            "removals": removals,
            "figures": record["figures"],
            "counts": record["counts"],
            "series": record["series"],
            "windowEvents": record["windowEvents"],
                "journal": record["journal"],
            "transients": transients,
        }
