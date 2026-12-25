from __future__ import annotations
import time
from .. import privacy, prverdict, statefold
from .. import workerset
from .receipts import orphan_finish_event


class JournalServeWatch:
    def _watch_apply(self, books: dict, event) -> dict | None:
        n = statefold.norm_type(event.type)
        if n not in ("worker started", "worker finished") or not event.worker:
            return None
        data = event.to_dict()
        ref = statefold.item_ref(data)
        desk = statefold.desk_for(data, ref)
        if not desk:
            return None
        book = books.setdefault((desk, event.worker),
                                statefold.LifecycleBook())
        return book.apply(ref["key"] if ref else "", n,
                          event.occurred_at or 0.0)

    def _build_watch(self, before_seq: int | None = None) -> dict | None:
        try:
            books: dict = {}
            seq = 1
            while True:
                page = self.journal.read(from_seq=seq, limit=4096)
                if not page.events:
                    break
                for s, ev in page.events:
                    if before_seq is not None and s >= before_seq:
                        return books
                    self._watch_apply(books, ev)
                seq = page.events[-1][0] + 1
                if len(page.events) < 4096:
                    break
            return books
        except Exception:
            return None

    # The alias book (GR #1539): desk-emitted worker names
    # bound to the runtime ids they name, learned from the
    # journal's own stored bindings and kept current by this
    # endpoint's appends. A worker is keyed by its runtime
    # id; a name resolves to it at ingest, so one worker can
    # never stand twice in the open set.
    def _build_aliases(self) -> dict:
        book: dict = {}
        try:
            seq = 1
            while True:
                page = self.journal.read(from_seq=seq, limit=4096)
                if not page.events:
                    break
                for _s, ev in page.events:
                    named = (ev.refs or {}).get("worker_named")
                    if named and ev.worker:
                        data0 = ev.to_dict()
                        desk0 = statefold.desk_for(
                            data0, statefold.item_ref(data0))
                        if desk0:
                            book[(desk0, str(named))] = ev.worker
                seq = page.events[-1][0] + 1
                if len(page.events) < 4096:
                    break
        except Exception:
            return {}
        return book

    def _canonicalize_event(self, data: dict, agent: str) -> list:
        """Bind a desk-emitted worker name to its runtime id
        at ingest (GR #1539). Returns the correction specs —
        (item key, started-at) for each standing lifecycle the
        name itself holds open in the watch — or [] when the
        event's worker already stands in id form, or no
        binding can be proved from the record. The binding
        rules, in order: a binding the journal already
        carries; the same-item standing join — exactly one
        runtime-id worker at this desk standing on this
        event's item. A name never binds to another name, and
        never on an ambiguous join."""
        worker = data.get("worker")
        if not worker or workerset.is_agent_id(str(worker)):
            return []
        if self.watch is None:
            return []
        desk = data.get("sub_contact") or agent
        canonical = self.alias_book.get((desk, str(worker)))
        ref = statefold.item_ref(data)
        if canonical is None and ref:
            candidates = []
            with self.watch_lock:
                books = list(self.watch.items())
            for (d, w), book in books:
                if d == desk and workerset.is_agent_id(str(w)) \
                        and len(str(w)) > 8 \
                        and ref["key"] in book.open_keys():
                    candidates.append(w)
            if len(candidates) == 1:
                canonical = candidates[0]
        if canonical is None or canonical == worker:
            return []
        specs = []
        with self.watch_lock:
            name_book = self.watch.get((desk, str(worker)))
            if name_book is not None:
                for key in name_book.open_keys():
                    lc = name_book.lifecycles.get(key) or {}
                    specs.append((key, lc.get("startedAt") or 0.0))
        refs_in = data.get("refs")
        refs = dict(refs_in) if isinstance(refs_in, dict) else {}
        refs["worker_named"] = str(worker)
        data["refs"] = refs
        data["worker"] = canonical
        self.alias_book[(desk, str(worker))] = canonical
        return specs

    def _watch_note(self, event, result) -> None:
        """Keep the watch current with one appended event,
        and judge a finish in the act. A start simply enters
        the book; a finish is _judge_finish's subject."""
        if self.watch is None or not result.inserted:
            return
        if statefold.norm_type(event.type) == "worker finished":
            self._judge_finish(event, result)
            return
        try:
            with self.watch_lock:
                self._watch_apply(self.watch, event)
        except Exception:
            pass

    def _judge_finish(self, event, result) -> None:
        """Flag a just-appended finish that landed with no
        standing start. Best-effort at the append point, as
        the webhook receipts are: the finish's own response
        stands whether or not the flag lands."""
        if self.watch is None or not result.inserted:
            return
        data = event.to_dict()
        ref = statefold.item_ref(data)
        desk = statefold.desk_for(data, ref)
        if not desk:
            return
        try:
            with self.watch_lock:
                if (desk, event.worker) not in self.watch:
                    # A worker the book has never seen: re-read
                    # its movements from the journal before
                    # judging — the book may predate them. The
                    # re-read stops before this finish's own
                    # sequence: the finish is the act being
                    # judged, not evidence standing before it.
                    fresh = self._build_watch(before_seq=result.seq)
                    if fresh is None:
                        return
                    self.watch = fresh
                reading = self._watch_apply(self.watch, event)
            if reading is None or reading["standing_start"]:
                return
            self.append_and_signal(orphan_finish_event(
                event, form=reading["form"] or "orphan",
                finish_seq=result.seq, desk=desk, now=time.time()))
        except Exception:
            pass
