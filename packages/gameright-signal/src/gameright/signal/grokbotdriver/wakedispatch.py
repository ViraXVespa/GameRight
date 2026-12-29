"""The serve's webhook wakes for Grok Bot personas.

The domain serve sends each registered persona's signed webhook
wake itself. A thread in the serve's process LISTENs on the
domain channel `gameright_domain`, where the deliveries insert
trigger fires at commit, and on each wake re-reads the pending
deliveries of every registered persona. It also reads them once
when its LISTEN stands, and again whenever it re-stands a lost
connection, so rows written while it was away go out then.

Each persona's pending rows go out through `deliver_pending`,
keyed by the persona's address: a signed POST to that persona's
webhook, and the row marked delivered only on a 2xx. That mark
is the delivery's ack. A persona whose POST failed is tried
again on a backoff timer that exists only while a failure
stands; nothing polls.

The listener connection only waits. The reads, the POSTs and
the marks run on a second connection, after the notices are
gathered, so no work runs inside the notify stream.
"""
from __future__ import annotations

import json
import sys
import threading
import time

from .realization import deliver_pending
from .webhooks import load_webhooks

DOMAIN_CHANNEL = "gameright_domain"

#: Backoff after a failed POST, in seconds; the last value repeats.
RETRY_BACKOFF = (5.0, 15.0, 60.0, 300.0)

#: Backoff before re-standing a lost listener connection.
RESTAND_BACKOFF = 5.0


def _log(message: str) -> None:
    print(f"grok-bot webhook wakes: {message}", file=sys.stderr, flush=True)


class WebhookWakeDispatcher:
    """One serve's dispatcher over its deployment's registered
    persona webhooks."""

    def __init__(self, dsn: str, webhooks_file, *, connect=None,
                 opener=None, backoff=RETRY_BACKOFF):
        self.dsn = dsn
        self.webhooks_file = webhooks_file
        self._connect = connect
        self._opener = opener
        self._backoff = tuple(backoff) or RETRY_BACKOFF
        self._failures = 0
        self._retry_at: float | None = None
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
    def dispatch_pending(self, db) -> dict:
        """Send every registered persona's pending deliveries.

        Returns {"acked": [...], "failed": [...], "personas": n}.
        The config is read on every pass, so a registration made
        while the serve runs stands from the next wake."""
        targets = load_webhooks(self.webhooks_file)
        acked: list[int] = []
        failed: list[dict] = []
        if not targets:
            return {"acked": acked, "failed": failed, "personas": 0}
        rows = db.execute(
            "SELECT DISTINCT addressee FROM deliveries"
            " WHERE delivered_at IS NULL AND addressee = ANY(%s)"
            " ORDER BY addressee",
            (sorted(targets),),
        ).fetchall()
        db.commit()
        for (persona,) in rows:
            target = targets[str(persona)]
            try:
                result = deliver_pending(
                    db, "", target["webhook_url"], target["secret"],
                    opener=self._opener, addressee=str(persona))
            except Exception as exc:  # the row stays pending
                try:
                    db.rollback()
                except Exception:
                    pass
                failed.append({"persona": str(persona), "error": str(exc)})
                continue
            acked.extend(result["acked"])
            for item in result["failed"]:
                failed.append({"persona": str(persona), **item})
        return {"acked": acked, "failed": failed, "personas": len(rows)}

    def _pass(self, db, reason: str) -> None:
        try:
            result = self.dispatch_pending(db)
        except Exception as exc:
            _log(f"{reason}: pass failed: {exc}")
            try:
                db.rollback()
            except Exception:
                pass
            self._schedule_retry()
            return
        if result["acked"]:
            _log(f"{reason}: delivered {result['acked']}")
        if result["failed"]:
            names = sorted({f["persona"] for f in result["failed"]})
            _log(f"{reason}: {len(result['failed'])} not delivered "
                 f"({', '.join(names)}); retrying on backoff")
            self._schedule_retry()
        else:
            self._failures = 0
            self._retry_at = None

    def _schedule_retry(self) -> None:
        delay = self._backoff[min(self._failures, len(self._backoff) - 1)]
        self._failures += 1
        self._retry_at = time.monotonic() + delay

    # -- the loop ----------------------------------------------------
    @staticmethod
    def _delivery_notice(payload: str) -> bool:
        try:
            data = json.loads(payload)
        except (ValueError, TypeError):
            return False
        return isinstance(data, dict) and data.get("table") == "deliveries"

    def _wait(self) -> float | None:
        if self._retry_at is None:
            return None
        return max(0.0, self._retry_at - time.monotonic())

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
                due = (self._retry_at is not None
                       and time.monotonic() >= self._retry_at)
                if woke or due:
                    self._pass(db, "delivery written" if woke else "retry")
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
