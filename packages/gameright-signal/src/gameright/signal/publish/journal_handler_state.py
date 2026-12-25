from __future__ import annotations
from .. import privacy, prverdict, statefold
from .receipts import FEED_WINDOW_SECONDS


class JournalHandlerState:
    def _state(self, query: dict, served_at: float):
        """The state form's reads (GR #1260): the full
        record; the patch since a cursor, with its wait;
        the long series; the point read. On the Postgres
        backend every form is the journal's own SQL view
        and its functions (stateview/) — one query
        returning the standing state whole; on the local
        backends the same forms are computed from the
        window read the feed serves, folded by statefold
        — the page's own fold, host-side."""
        if hasattr(self.__class__._serve.journal, "standing_record"):
            return self.__class__._serve.standing_answer(query, served_at)

        def param(name):
            values = query.get(name)
            if not values:
                return None
            try:
                return int(values[0])
            except ValueError:
                return None

        window_start = served_at - FEED_WINDOW_SECONDS
        samples_floor = window_start - 3600.0
        if query.get('initial', [None])[0] is not None:
            # The bounded initial read (GR #1354): the
            # first paint's slice of the standing state,
            # inside the Author's bar — "The initial view
            # should be like... 0.5 seconds. Tops." On
            # the view path the answer is the maintained
            # cache's row alone (the pump refreshes it on
            # the append cadence; a cold cache refreshes
            # once here), so the read's cost is the
            # present's size, never the journal's. On the
            # local backends the same slice is derived
            # from the head record the fold computes.
            # The whole record follows behind the paint
            # over the standing forms, unbroken.
            return self._state_initial(query, served_at)
        if query.get('series', [None])[0] == 'long':
            return self._state_series(query, served_at, window_start, samples_floor)
        at_raw = query.get("at", [None])[0]
        if at_raw is not None:
            handled, answer = self._state_at(query, served_at, window_start, samples_floor, at_raw)
            if handled:
                return answer
        from_seq = param("from_seq")
        if from_seq is not None:
            return self._state_from_seq(query, served_at, window_start, samples_floor, param, from_seq)
        if self.__class__._serve.view_backed:
            head, record = self.__class__._serve.view_head_record(served_at)
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": head,
                "state": record,
            }
        pairs = self.__class__._serve.window_pairs(served_at)
        head = self.__class__._serve.head_seq()
        record = self.__class__._serve.head_record(pairs, head, served_at)
        return {
            "envelope": statefold.STATE_ENVELOPE,
            "served_at": served_at,
            "latest": head,
            "state": record,
        }

    def _state_initial(self, query, served_at):
        if self.__class__._serve.view_backed:
            seq, bounded, computed_at = \
                self.__class__._serve.journal.state_initial()
            if not bounded:
                self.__class__._serve.journal.refresh_initial(served_at)
                seq, bounded, computed_at = \
                    self.__class__._serve.journal.state_initial()
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": seq,
                "initial": True,
                "initial_age": (served_at - computed_at
                                if computed_at else None),
                "state": bounded,
            }
        pairs = self.__class__._serve.window_pairs(served_at)
        head = self.__class__._serve.head_seq()
        record = self.__class__._serve.head_record(pairs, head, served_at)
        return {
            "envelope": statefold.STATE_ENVELOPE,
            "served_at": served_at,
            "latest": head,
            "initial": True,
            "state": statefold.bounded_record(record),
        }

    def _state_series(self, query, served_at, window_start, samples_floor):
        if self.__class__._serve.view_backed:
            series = self.__class__._serve.journal.state_long_series(
                self.__class__._serve.head_seq(), window_start, served_at,
                samples_floor)
            samples = self.__class__._serve.journal.state_samples(samples_floor)
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": self.__class__._serve.head_seq(),
                "users_from": samples[0][0] if samples else None,
                "series": series,
            }
        pairs = self.__class__._serve.window_pairs(served_at)
        ordered = statefold.order_events(pairs)
        series = statefold.long_series(
            ordered, served_at * 1000.0, self.__class__._serve.samples_snapshot())
        samples = self.__class__._serve.samples_snapshot()
        return {
            "envelope": statefold.STATE_ENVELOPE,
            "served_at": served_at,
            "latest": self.__class__._serve.head_seq(),
            "users_from": samples[0][0] if samples else None,
            "series": series,
        }

    def _state_at(self, query, served_at, window_start, samples_floor, at_raw):
        try:
            at = float(at_raw)
        except ValueError:
            at = None
        if at is not None:
            if self.__class__._serve.view_backed:
                counts = self.__class__._serve.journal.state_counts_at(
                    self.__class__._serve.head_seq(), window_start, at,
                    samples_floor)
                return True,  {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": self.__class__._serve.head_seq(),
                    "at": at,
                    "desks": counts["desks"],
                    "workers": counts["workers"],
                }
            pairs = self.__class__._serve.window_pairs(served_at)
            ordered = statefold.order_events(pairs)
            counts = statefold.point_counts(ordered, at * 1000.0)
            return True,  {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": self.__class__._serve.head_seq(),
                "at": at,
                "desks": counts["desks"],
                "workers": counts["workers"],
            }
        return False, None

