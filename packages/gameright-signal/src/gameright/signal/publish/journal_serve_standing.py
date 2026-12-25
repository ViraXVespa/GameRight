from __future__ import annotations
from .. import privacy, prverdict, statefold


class JournalServeStanding:
    def standing_answer(self, query: dict, served_at: float) -> dict:
        """``/state`` from the standing rows (GR #1656).

        Neither route calls ``signal_record``,
        ``signal_series_json``, ``signal_facts``, or the
        host-side window fold. The patch form (GR #1696)
        is the diff of the bounded records its two ends
        stand on — the subjects the window changed, the
        removals for the rows it closed — never the head
        record's whole held set under a patch label.
        """
        def param(name):
            values = query.get(name)
            if not values:
                return None
            try:
                return int(values[0])
            except ValueError:
                return None

        head, record = self.journal.standing_record(served_at)
        if query.get("initial", [None])[0] is not None:
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": head,
                "initial": True,
                "initial_age": 0,
                "state": self.bounded_at(head, record),
            }
        if query.get("series", [None])[0] == "long":
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": head,
                "series": self.journal.standing_series(),
            }
        at_raw = query.get("at", [None])[0]
        if at_raw is not None:
            try:
                at = float(at_raw)
            except ValueError:
                at = None
            if at is not None:
                counts = self.journal.standing_counts_at(at)
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head,
                    "at": at,
                    "desks": counts["desks"],
                    "workers": counts["workers"],
                }
        from_seq = param("from_seq")
        if from_seq is not None:
            wait = param("wait") or 0
            wait = max(0, min(wait, 30))
            if wait and head <= from_seq:
                snapshot = self.append_count[0]
                with self.append_cond:
                    self.append_cond.wait_for(
                        lambda: self.append_count[0] != snapshot,
                        timeout=wait)
                head, record = self.journal.standing_record(served_at)
            if from_seq > head:
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head,
                    "reset": True,
                    "from": from_seq,
                    "to": head,
                    "state": self.bounded_at(head, record),
                }
            bounded = self.bounded_at(head, record)
            old = self.bounded_cursor(from_seq)
            if old is None:
                # A cursor whose bounded record the serve
                # no longer keeps (GR #1696): the answer
                # is a fresh bounded record under reset,
                # never a patch computed against a record
                # the reader never stood on.
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head,
                    "reset": True,
                    "from": from_seq,
                    "to": head,
                    "state": bounded,
                }
            subjects, removals = statefold.diff_records(old, bounded)
            read = self.journal.read(from_seq=from_seq + 1, limit=200)
            transients = [
                statefold.served_event(ev, seq)
                for seq, ev in read.events
            ]
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": head,
                "patch": True,
                "from": from_seq,
                "to": head,
                "subjects": subjects,
                "removals": removals,
                "figures": record.get("figures"),
                "counts": record.get("counts"),
                "windowEvents": record.get("windowEvents"),
                "journal": record.get("journal"),
                "transients": transients,
            }
        return {
            "envelope": statefold.STATE_ENVELOPE,
            "served_at": served_at,
            "latest": head,
            "state": self.bounded_at(head, record),
        }
