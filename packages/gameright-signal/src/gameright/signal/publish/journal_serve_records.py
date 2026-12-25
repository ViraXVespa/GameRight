from __future__ import annotations
from .. import privacy, prverdict, statefold
from .receipts import FEED_WINDOW_SECONDS


class JournalServeRecords:
    def note_viewers(self, identity: str, now: float) -> int:
        watching = self.viewers.note(identity, now)
        with self.samples_lock:
            self.viewer_samples.append((now, watching))
            floor = now - FEED_WINDOW_SECONDS - 3600.0
            while self.viewer_samples and self.viewer_samples[0][0] < floor:
                self.viewer_samples.pop(0)
        return watching

    def samples_snapshot(self) -> list:
        with self.samples_lock:
            return list(self.viewer_samples)

    def window_pairs(self, served_at: float):
        return self.journal.read_window(served_at - FEED_WINDOW_SECONDS).events

    def head_seq(self) -> int:
        top = self.journal.tail(1)
        return top.events[0][0] if top.events else 0

    def _count_at(self, seq: int) -> int | None:
        """The journal's length as it stood at a sequence:
        the count of its entries at or below it — the journal
        figure's primary for a record standing at that head
        (GR #1542). A read that fails names no count."""
        try:
            total = 0
            from_seq = 1
            while True:
                page = self.journal.read(from_seq=from_seq, limit=4096)
                if not page.events:
                    break
                for s, _ev in page.events:
                    if s <= seq:
                        total += 1
                    else:
                        return total
                from_seq = page.events[-1][0] + 1
                if len(page.events) < 4096:
                    break
            return total
        except Exception:
            return None

    def record_at(self, pairs: list, seq: int, served_at: float, *,
                  full: bool) -> dict:
        """The state record standing at a journal sequence:
        the fold over the window's events at or below it.
        ``full`` carries the figures and the default series;
        a cursor record carries the subjects alone."""
        below = [(s, ev) for s, ev in pairs if s <= seq]
        return statefold.build_record(
            below, now=served_at, samples=self.samples_snapshot(),
            subjects_only=not full, journal_total=self._count_at(seq))

    def head_record(self, pairs: list, head: int, served_at: float) -> dict:
        with self.state_lock:
            if self.state_cache["record"] is not None and \
                    self.state_cache["head"] == head and \
                    served_at - self.state_cache["built"] < 60.0:
                return self.state_cache["record"]
        record = self.record_at(pairs, head, served_at, full=True)
        with self.state_lock:
            self.state_cache.update(head=head, record=record, built=served_at)
            self.cursor_cache[head] = record
        return record

    def cursor_record(self, pairs: list, seq: int, served_at: float) -> dict:
        with self.state_lock:
            record = self.cursor_cache.get(seq)
        if record is not None:
            return record
        record = self.record_at(pairs, seq, served_at, full=False)
        with self.state_lock:
            self.cursor_cache[seq] = record
            while len(self.cursor_cache) > 8:
                self.cursor_cache.pop(next(iter(self.cursor_cache)))
        return record

    def view_head_record(self, served_at: float):
        """The view's record under the state cache's own
        rule (rebuilt when the head moves, or when the cache
        has stood a minute — the window's edge moves with
        the clock), with the head the record stands at."""
        head = self.head_seq()
        with self.state_lock:
            if self.state_cache["record"] is not None and \
                    self.state_cache["head"] == head and \
                    served_at - self.state_cache["built"] < 60.0:
                return head, self.state_cache["record"]
        latest, record = self.journal.state_record(served_at)
        with self.state_lock:
            self.state_cache.update(head=latest, record=record,
                               built=served_at)
            self.cursor_cache[latest] = record
        return latest, record

    def view_cursor_record(self, seq: int, served_at: float) -> dict:
        """A patch's other side on the view path: the
        subjects standing at the cursor, from the journal's
        own subjects function, kept in the same small cache."""
        with self.state_lock:
            record = self.cursor_cache.get(seq)
        if record is not None:
            return record
        record = self.journal.state_subjects(
            seq, served_at - FEED_WINDOW_SECONDS)
        with self.state_lock:
            self.cursor_cache[seq] = record
            while len(self.cursor_cache) > 8:
                self.cursor_cache.pop(next(iter(self.cursor_cache)))
        return record

    def note_read(self, identity: str, now: float) -> int:
        """One public read's viewer note: the publisher's
        count, and — on the view path — the sample noted in
        the journal, where the view's Users series reads it."""
        watching = self.note_viewers(identity, now)
        if self.view_backed:
            self.journal.note_viewer_sample(
                now, watching,
                now - FEED_WINDOW_SECONDS - 3600.0)
        return watching

    def bounded_at(self, head: int, record: dict) -> dict:
        """The bounded record standing at a head, derived
        once from the head's record and kept for the
        patches that stand on it."""
        with self.state_lock:
            bounded = self.bounded_cache.get(head)
        if bounded is not None:
            return bounded
        bounded = statefold.bounded_record(record)
        with self.state_lock:
            self.bounded_cache[head] = bounded
            while len(self.bounded_cache) > 8:
                self.bounded_cache.pop(next(iter(self.bounded_cache)))
        return bounded

    def bounded_cursor(self, seq: int) -> dict | None:
        """The bounded record a reader's cursor stands
        on: the kept record for a served head; the empty
        record for the journal's foot (a cursor of zero
        holds nothing, and its patch is the present set
        whole, carried as subjects); or None where the
        serve no longer keeps the cursor's record."""
        if seq == 0:
            return {}
        with self.state_lock:
            return self.bounded_cache.get(seq)
