from __future__ import annotations
from ..envelope import make_event
from .digests import _Session, _TYPE_ORDER


class SurfaceEvents:
    def _started_event(self, session: _Session, now: float):
        worker = self._record(session, state="running")
        return make_event(
            "worker.started", occurred_at=worker.started_at,
            observed_at=now, provenance="observed",
            source_key=f"runtime:{worker.worker_id}:started:{worker.started_at:.3f}",
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "parent": worker.parent},
            summary=f"Worker {worker.worker_id} started (observed)",
            label=worker.label,
        )

    def _finished_event(self, session: _Session, now: float):
        stamp = self._finished_stamp(session)
        worker = self._record(session, state="finished", finished_at=stamp)
        return make_event(
            "worker.finished", occurred_at=stamp,
            observed_at=now, provenance="observed",
            source_key=f"runtime:{worker.worker_id}:finished:{stamp:.3f}",
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "proof_ref": "",
                  "parent": worker.parent},
            summary=f"Worker {worker.worker_id} finished (observed)",
        )

    def _activity_event(self, session: _Session, seq_key: str,
                        call: tuple[float, str], now: float):
        occurred, summary = call
        return make_event(
            "worker.activity", occurred_at=occurred,
            observed_at=now, provenance="observed",
            source_key=f"runtime:{session.session_id}:activity:{seq_key}",
            source_record={"worker": session.session_id,
                           "seq": seq_key, "summary": summary},
            ingress=self.name,
            sub_contact=self._desk_of(session), worker=session.session_id,
            refs={"parent": session.parent},
            summary=summary,
        )

    def _screen_of(self, session: _Session):
        """The session's screen as it stands: its newest
        own call — the greatest occurred_at among its
        calls, the latest read winning a tie — as
        (seq_key, (occurred_at, summary)), or None where
        the session has no own call to show."""
        best = None
        for seq_key, call in session.calls.items():
            if best is None or call[0] >= best[1][0]:
                best = (seq_key, call)
        return best

    def _screen_key(self, session: _Session, seq_key: str) -> str:
        return (f"worker.screen|runtime:{session.session_id}"
                f":screen:{seq_key}")

    def _screen_event(self, session: _Session, seq_key: str,
                      call: tuple[float, str], now: float):
        occurred, summary = call
        return make_event(
            "worker.screen", occurred_at=occurred,
            observed_at=now, provenance="observed",
            source_key=f"runtime:{session.session_id}:screen:{seq_key}",
            source_record={"worker": session.session_id,
                           "seq": seq_key, "summary": summary},
            ingress=self.name,
            sub_contact=self._desk_of(session), worker=session.session_id,
            refs={"screen_status":
                  "finished" if session.finish is not None else "standing",
                  "parent": session.parent},
            summary=summary,
        )

    def _derive(self, now: float) -> list:
        events = []
        # Handoffs read in any transcript state their
        # worker's finish, wherever the worker's own
        # scaffolding stands.
        for worker_id, finish in self._handoffs.items():
            session = self._sessions.get(worker_id)
            if session is not None and session.finish is None:
                session.finish = finish
        for session in self._sessions.values():
            if session.created_at is None:
                continue  # a session no header stands for
            if not session.parent and not self.root_workers:
                continue  # a root, in a store shape where a
                # root is not a worker
            started_key = self._started_key(session)
            if started_key not in self._derived:
                self._derived.add(started_key)
                events.append(self._started_event(session, now))
            if session.parent and session.finish is not None:
                finished_key = self._finished_key(session)
                if finished_key not in self._derived:
                    self._derived.add(finished_key)
                    events.append(self._finished_event(session, now))
            for seq_key, call in session.calls.items():
                activity_key = (f"worker.activity|runtime:{session.session_id}"
                                f":activity:{seq_key}")
                if activity_key not in self._derived:
                    self._derived.add(activity_key)
                    events.append(self._activity_event(
                        session, seq_key, call, now))
            screen = self._screen_of(session)
            if screen is not None:
                seq_key, call = screen
                screen_key = self._screen_key(session, seq_key)
                if screen_key not in self._derived:
                    self._derived.add(screen_key)
                    events.append(self._screen_event(
                        session, seq_key, call, now))
        events.sort(key=lambda e: (e.occurred_at, _TYPE_ORDER.get(e.type, 9)))
        return events

    def _baseline_now(self) -> None:
        """The first poll's silent half: every movement the
        standing scaffolding already states is marked
        derived, so nothing standing fires — movement is
        what changes after the baseline."""
        for worker_id, finish in self._handoffs.items():
            session = self._sessions.get(worker_id)
            if session is not None and session.finish is None:
                session.finish = finish
        for session in self._sessions.values():
            if session.created_at is None:
                continue
            if not session.parent and not self.root_workers:
                continue
            self._derived.add(self._started_key(session))
            if session.parent and session.finish is not None:
                self._derived.add(self._finished_key(session))
            for seq_key in session.calls:
                self._derived.add(
                    f"worker.activity|runtime:{session.session_id}"
                    f":activity:{seq_key}")
            screen = self._screen_of(session)
            if screen is not None:
                self._derived.add(self._screen_key(session, screen[0]))
