"""The serve's webhook wakes for Grok Bot personas.

The domain serve LISTENs on gameright_domain and, on each
delivery's insert notice, when its LISTEN stands, and after a
reconnect, sends each registered persona's pending deliveries
through deliver_pending as signed webhook POSTs. A row is
marked delivered only on a 2xx. Each persona keeps its own retry
state; a retry timer exists only while a retryable failure
stands. The listener connection only waits: reads, POSTs and
marks run on a second connection after the notices are gathered.
"""
from __future__ import annotations

import json
import threading
import time

from .realization import deliver_pending
from .wakeretry import (
    RETRY_BACKOFF, PersonaRetry, WakeRetryMixin, _log,
    fingerprint, record_recovered,
)
from .webhooks import load_webhooks

DOMAIN_CHANNEL = "gameright_domain"

#: Backoff before re-standing a lost listener connection.
RESTAND_BACKOFF = 5.0


class WebhookWakeDispatcher(WakeRetryMixin):
    """One serve's dispatcher over its deployment's registered
    persona webhooks."""

    def __init__(self, dsn: str, webhooks_file, *, connect=None,
                 opener=None, backoff=RETRY_BACKOFF, clock=None):
        self.dsn = dsn
        self.webhooks_file = webhooks_file
        self._connect = connect
        self._opener = opener
        self._backoff = tuple(backoff) or RETRY_BACKOFF
        self._clock = clock or time.monotonic
        self._retries: dict[str, PersonaRetry] = {}
        self._pass_failures = 0
        self._pass_retry_at: float | None = None
        self.stop = threading.Event()
        self.thread: threading.Thread | None = None

    # -- connections -------------------------------------------------
    def _open(self, name: str, autocommit: bool):
        if self._connect is not None:
            conn = self._connect()
        else:
            import psycopg

            conn = psycopg.connect(self.dsn, application_name=name)
        conn.autocommit = autocommit
        return conn

    # -- one pass ----------------------------------------------------
    def dispatch_pending(self, db, *, retries_only: bool = False) -> dict:
        """Send every eligible persona's pending deliveries.

        Returns {"acked": [...], "failed": [...], "personas": n}.
        The config is read on every pass, so a registration made
        while the serve runs stands from the next wake. With
        retries_only, only personas whose own retry is due, or
        whose registration changed, are sent."""
        targets = load_webhooks(self.webhooks_file)
        acked: list[int] = []
        failed: list[dict] = []
        changed: set[str] = set()
        for persona, state in list(self._retries.items()):
            if persona not in targets:
                del self._retries[persona]
            elif state.fingerprint != fingerprint(targets[persona]):
                del self._retries[persona]
                changed.add(persona)
        if not targets:
            return {"acked": acked, "failed": failed, "personas": 0}
        rows = db.execute(
            "SELECT DISTINCT addressee FROM deliveries"
            " WHERE delivered_at IS NULL AND addressee = ANY(%s)"
            " ORDER BY addressee",
            (sorted(targets),),
        ).fetchall()
        db.commit()
        pending = [str(persona) for (persona,) in rows]

        # Rows acked by another reader need no retry. A stopped
        # persona stays stopped for later deliveries as well.
        for persona, state in list(self._retries.items()):
            if persona not in pending and not state.stopped:
                del self._retries[persona]

        for persona, state in self._retries.items():
            if (state.unrecorded is not None and state.retry_at is not None
                    and self._clock() >= state.retry_at):
                self._record_stop(db, persona, state)

        for persona in pending:
            state = self._retries.get(persona)
            if state is not None:
                if (state.stopped or state.retry_at is None
                        or self._clock() < state.retry_at):
                    continue
            elif retries_only and persona not in changed:
                continue
            target = targets[persona]
            try:
                result = deliver_pending(
                    db, "", target["webhook_url"], target["secret"],
                    opener=self._opener, addressee=persona,
                    stop_on_failure=True)
            except Exception as exc:  # the row stays pending
                self._rollback(db)
                items = [{"error": str(exc)}]
            else:
                acked.extend(result["acked"])
                items = list(result["failed"])
                if result["acked"]:
                    try:
                        record_recovered(db, persona)
                    except Exception as exc:
                        self._rollback(db)
                        _log(f"{persona}: recovery not recorded: "
                             f"{type(exc).__name__}")
            if not items:
                self._retries.pop(persona, None)
                continue
            failed.extend({"persona": persona, **item} for item in items)
            self._failed(db, persona, target, items)
        return {"acked": acked, "failed": failed, "personas": len(rows)}

    # -- the loop ----------------------------------------------------
    @staticmethod
    def _delivery_notice(payload: str) -> bool:
        try:
            data = json.loads(payload)
        except (ValueError, TypeError):
            return False
        return isinstance(data, dict) and data.get("table") == "deliveries"

    def run(self) -> None:
        listener = None
        db = None
        while not self.stop.is_set():
            try:
                if listener is None:
                    listener = self._open("serve-webhook-listen", True)
                    listener.execute(f"LISTEN {DOMAIN_CHANNEL}")
                    db = self._open("serve-webhook-act", False)
                    self._pass(db, "listen stood")
                timeout = self._wait()
                # Wait for the first notice (or the retry
                # timer), then take whatever else already
                # stands without waiting. The stream with no
                # timeout stays open after a notice, so the
                # wait ends at the first one; the work runs
                # after the stream is done, on the acting
                # connection.
                woke = False
                for notice in listener.notifies(timeout=timeout):
                    if self._delivery_notice(notice.payload):
                        woke = True
                    break
                for notice in listener.notifies(timeout=0.0):
                    if self._delivery_notice(notice.payload):
                        woke = True
                if self.stop.is_set():
                    break
                now = self._clock()
                pass_due = (self._pass_retry_at is not None
                            and now >= self._pass_retry_at)
                due = any(at <= now for at in self._deadlines())
                if woke or due:
                    reason = ("delivery written" if woke else
                              "pass retry" if pass_due else "retry")
                    self._pass(db, reason)
            except Exception as exc:
                _log(f"listener lost: {exc}")
                for conn in (listener, db):
                    try:
                        if conn is not None:
                            conn.close()
                    except Exception:
                        pass
                listener = None
                db = None
                self.stop.wait(RESTAND_BACKOFF)
        for conn in (listener, db):
            try:
                if conn is not None:
                    conn.close()
            except Exception:
                pass

    def start(self) -> threading.Thread:
        self.thread = threading.Thread(
            target=self.run, daemon=True, name="signal-grok-bot-webhook-wakes")
        self.thread.start()
        return self.thread


def start_webhook_wakes(dsn: str, deployment) -> WebhookWakeDispatcher:
    """Start the serve's webhook wake dispatcher for a deployment."""
    from .webhooks import webhooks_path

    dispatcher = WebhookWakeDispatcher(dsn, webhooks_path(deployment))
    dispatcher.start()
    return dispatcher
