"""Per-persona retry state and visible failures for webhook wakes."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import timezone
from email.utils import parsedate_to_datetime

#: Backoff after a failed POST, in seconds; the last value repeats.
RETRY_BACKOFF = (5.0, 15.0, 60.0, 300.0)
RETRY_AFTER_MAX = 3600.0
PERMANENT_STATUSES = frozenset({401, 403, 404, 410})


def parse_retry_after(value, *, now: float | None = None) -> float | None:
    """Retry-After as delay seconds or an HTTP date, clamped to
    between zero and one hour; None when absent or unreadable."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if re.fullmatch(r"[0-9]+", text):
        digits = text.lstrip("0") or "0"
        if len(digits) > 6:
            return RETRY_AFTER_MAX
        return min(float(int(digits)), RETRY_AFTER_MAX)
    try:
        date = parsedate_to_datetime(text)
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        delay = date.timestamp() - (time.time() if now is None else now)
    except (TypeError, ValueError, IndexError, OverflowError):
        return None
    return min(RETRY_AFTER_MAX, max(0.0, delay))


class RetryAfterCapture:
    """An opener that keeps the Retry-After of a 429 or 503 answer."""

    def __init__(self, opener=None):
        self.opener = opener
        self.retry_after: str | None = None

    def _take(self, status, resp) -> None:
        if status not in (429, 503):
            return
        headers = getattr(resp, "headers", None)
        if headers is None:
            headers = getattr(resp, "hdrs", None)
        if headers is not None and hasattr(headers, "items"):
            for key, value in headers.items():
                if str(key).lower() == "retry-after":
                    self.retry_after = str(value)
                    break

    def __call__(self, req, timeout=10.0):
        self.retry_after = None
        open_fn = self.opener or urllib.request.urlopen
        try:
            resp = open_fn(req, timeout=timeout)
        except urllib.error.HTTPError as err:
            self._take(err.code, err)
            raise
        self._take(int(getattr(resp, "status", 200)), resp)
        return resp


def failure_item(row_id: int, status: int, body: str,
                 retry_after: str | None) -> dict:
    item = {"id": row_id, "status": status, "error": body[:200]}
    if retry_after is not None:
        item["retry_after"] = retry_after
    return item


def fingerprint(target: dict) -> bytes:
    """An in-memory mark of one persona's URL and secret; never
    written to the layer or the log."""
    return hashlib.sha256(json.dumps(
        [target["webhook_url"], target["secret"]]).encode("utf-8")).digest()


@dataclass
class PersonaRetry:
    fingerprint: bytes
    failures: int = 0
    retry_at: float | None = None
    stopped: bool = False
    unrecorded: str | None = None


def backoff_delay(backoff, failures: int) -> float:
    return backoff[min(failures, len(backoff) - 1)]


def trigger_name(persona: str) -> str:
    return f"grok-bot-webhook:{persona}"


def record_stopped(db, persona: str, detail: str) -> None:
    """Record a refused wake through the serve's receipts writer;
    the signal page reads these rows in its Triggers panel."""
    from ..domainwrite.writer import DomainWriter

    DomainWriter(db).trigger_firing(trigger_name(persona), "refused", detail)


def record_recovered(db, persona: str) -> None:
    """Stamp success on a persona's trigger when a refused wake
    stands there, including one recorded before a restart."""
    name = trigger_name(persona)
    row = db.execute(
        "SELECT 1 FROM triggers t WHERE t.name = %s AND EXISTS ("
        " SELECT 1 FROM trigger_fires f WHERE f.trigger_id = t.id"
        " AND (t.last_success_at IS NULL"
        " OR f.fired_at > t.last_success_at))",
        (name,),
    ).fetchone()
    if row is not None:
        from ..domainwrite.writer import DomainWriter

        DomainWriter(db).trigger_firing(name, "delivered")
    else:
        db.commit()


def _log(message: str) -> None:
    print(f"grok-bot webhook wakes: {message}", file=sys.stderr, flush=True)


class WakeRetryMixin:
    @staticmethod
    def _rollback(db) -> None:
        try:
            db.rollback()
        except Exception:
            pass

    def _failed(self, db, persona: str, target: dict,
                items: list[dict]) -> None:
        state = self._retries.get(persona)
        if state is None:
            state = PersonaRetry(fingerprint=fingerprint(target))
            self._retries[persona] = state
        delay = backoff_delay(self._backoff, state.failures)
        state.failures += 1
        permanent = next(
            (item for item in items
             if item.get("status") in PERMANENT_STATUSES), None)
        if permanent is not None:
            state.stopped = True
            state.retry_at = None
            state.unrecorded = (
                f"Grok Bot webhook wake to {persona} refused with HTTP "
                f"{permanent['status']} on delivery #{permanent.get('id')}; "
                "deliveries stay pending until the persona's webhook "
                "is registered again or the serve restarts")
            self._record_stop(db, persona, state)
            return
        asked = [
            value for item in items
            if item.get("status") in (429, 503)
            for value in [parse_retry_after(item.get("retry_after"))]
            if value is not None
        ]
        if asked:
            delay = max(asked)
        state.retry_at = self._clock() + delay

    def _record_stop(self, db, persona: str, state: PersonaRetry) -> None:
        try:
            record_stopped(db, persona, state.unrecorded or "")
        except Exception as exc:
            self._rollback(db)
            _log(f"{persona}: permanent failure not recorded: "
                 f"{type(exc).__name__}")
            # Retry only the record; the persona's wakes stay stopped.
            state.retry_at = self._clock() + backoff_delay(
                self._backoff, state.failures - 1)
            state.failures += 1
        else:
            state.unrecorded = None
            state.retry_at = None

    def _pass(self, db, reason: str) -> None:
        retries_only = reason == "retry"
        try:
            if retries_only:
                result = self.dispatch_pending(db, retries_only=True)
            else:
                result = self.dispatch_pending(db)
        except Exception as exc:
            _log(f"{reason}: pass failed: {exc}")
            self._rollback(db)
            delay = backoff_delay(self._backoff, self._pass_failures)
            self._pass_failures += 1
            self._pass_retry_at = self._clock() + delay
            return
        if not retries_only:
            self._pass_failures = 0
            self._pass_retry_at = None
        if result["acked"]:
            _log(f"{reason}: delivered {result['acked']}")
        if result["failed"]:
            for persona in sorted({f["persona"] for f in result["failed"]}):
                state = self._retries.get(persona)
                action = ("stopped; permanent refusal"
                          if state is not None and state.stopped
                          else "retrying on backoff")
                _log(f"{reason}: {persona} not delivered; {action}")

    def _deadlines(self) -> list[float]:
        times = [state.retry_at for state in self._retries.values()
                 if state.retry_at is not None]
        if self._pass_retry_at is not None:
            times.append(self._pass_retry_at)
        return times

    def _wait(self) -> float | None:
        times = self._deadlines()
        if not times:
            return None
        return max(0.0, min(times) - self._clock())
