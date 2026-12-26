from __future__ import annotations
from .vocabulary import RelayEntry, RelayRefusal


class RelayAnswers:
    def answer(self, entry_id: int, by_worker: str,
               answer: str) -> RelayEntry:
        """The answer, as one act: the answer, its
        answerer, and its moment written to the entry's
        row, the relay notice fired at commit — the
        write the waiter hangs on. A desk closing an
        entry by hand is this same write with the
        desk's closing words as the answer (see
        :meth:`close`). An entry that already stands
        answered refuses a second answer: an answer is
        a write that stands."""
        if not str(answer or "").strip():
            raise RelayRefusal(
                "the answer carries no text — an answer is "
                "the direction, stated")

        def body() -> RelayEntry:
            entry = self._entry(entry_id)
            if not entry.open:
                raise RelayRefusal(
                    f"relay entry {entry.id} already stands "
                    f"answered by {entry.answered_by_name} — "
                    "an answer is a write that stands")
            answerer = self._worker(by_worker)
            self._check_authority(entry, answerer)
            self.db.execute(
                "UPDATE relay_entries SET answer = %s,"
                " answered_by = %s, answered_at = now()"
                " WHERE id = %s",
                (str(answer), answerer["id"], entry.id),
            )
            answered = self._entry(entry.id)
            self._note_relay(answered)
            self._note_domain(
                "relay_entries", answered.id, answered.from_worker_name)
            return answered

        return self._transact(body)

    def close(self, entry_id: int, by_worker: str,
              note: str) -> RelayEntry:
        """A desk closing an entry by hand: the answer
        write with the desk's closing words as the
        answer, under the same authority. The waiter
        reads the close as its answer — a wait ends by
        a write it reads, never by silence."""
        return self.answer(entry_id, by_worker, note)

    def resume(self, worker: str) -> RelayEntry:
        """The resume's act: the asker's flag cleared,
        in the act of resuming. The flag clears only on
        an answered entry — a resume over an unanswered
        entry refuses, naming the standing wait: the
        flag is the wait's standing state, and clearing
        it early would unpark the worker in the record
        while it still waits in the world."""

        def body() -> RelayEntry:
            row = self._worker(worker)
            flag = row["direction_relay_id"]
            if flag is None:
                raise RelayRefusal(
                    f"{worker} stands under no relay flag — "
                    "nothing to resume")
            entry = self._entry(int(flag))
            if entry.open:
                raise RelayRefusal(
                    f"relay entry {entry.id} still stands "
                    "unanswered — the wait stands, and the "
                    "flag clears only on an answer")
            self.db.execute(
                "UPDATE workers SET direction_relay_id = NULL"
                " WHERE id = %s",
                (row["id"],),
            )
            self._note_domain("workers", int(row["id"]), str(row["name"]))
            return entry

        return self._transact(body)
