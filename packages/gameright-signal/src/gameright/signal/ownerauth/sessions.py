"""The gate's standing state (GR #2338): the pending
device grants and the held owner sessions, in the
serve's process alone.

A pending grant holds its device code server-side;
the browser holds only the pending id. A session
holds the owner's token record server-side; the
browser holds only the session id. Nothing here is
written anywhere: a serve restart ends every
session, and the owner signs in again — the gate
keeps no credential at rest beyond the App's own
configuration.
"""
from __future__ import annotations

import secrets
import threading
import time

#: A session whose token states no expiry stands
#: this long from its last renewal — the App's own
#: user-token span, mirrored.
SESSION_SPAN = 8 * 3600


class OwnerSessions:
    def __init__(self, clock=time.time):
        self._clock = clock
        self._lock = threading.Lock()
        self._pending: dict[str, dict] = {}
        self._sessions: dict[str, dict] = {}

    # -- pending grants ---------------------------------------------

    def add_pending(self, grant: dict) -> str:
        now = self._clock()
        pending_id = secrets.token_urlsafe(32)
        with self._lock:
            self._pending[pending_id] = {
                "device_code": grant["device_code"],
                "user_code": grant.get("user_code", ""),
                "verification_uri": grant.get(
                    "verification_uri", "https://github.com/login/device"),
                "interval": float(grant.get("interval") or 5),
                "next_poll_at": now,
                "expires_at": now + float(grant.get("expires_in") or 900),
            }
        return pending_id

    def pending(self, pending_id: str) -> dict | None:
        now = self._clock()
        with self._lock:
            record = self._pending.get(pending_id or "")
            if record is None:
                return None
            if record["expires_at"] <= now:
                del self._pending[pending_id]
                return None
            return dict(record)

    def defer_poll(self, pending_id: str, *, slow_down: bool = False) -> None:
        with self._lock:
            record = self._pending.get(pending_id or "")
            if record is None:
                return
            if slow_down:
                record["interval"] += 5
            record["next_poll_at"] = self._clock() + record["interval"]

    def drop_pending(self, pending_id: str) -> None:
        with self._lock:
            self._pending.pop(pending_id or "", None)

    # -- sessions -----------------------------------------------------

    def establish(self, pending_id: str, token: dict, owner: str) -> str:
        session_id = secrets.token_urlsafe(32)
        with self._lock:
            self._pending.pop(pending_id or "", None)
            self._sessions[session_id] = {
                "owner": owner, "token": dict(token)}
        return session_id

    def session(self, session_id: str) -> dict | None:
        with self._lock:
            record = self._sessions.get(session_id or "")
            return dict(record) if record else None

    def replace_token(self, session_id: str, token: dict) -> None:
        with self._lock:
            record = self._sessions.get(session_id or "")
            if record is not None:
                record["token"] = dict(token)

    def drop(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id or "", None)


def token_record(answer: dict, now: float) -> dict:
    """One issued token as the session holds it: the
    token itself, its refresh token where GitHub
    issued one, and its expiry where it stated one."""
    record = {"access_token": answer["access_token"]}
    if answer.get("refresh_token"):
        record["refresh_token"] = answer["refresh_token"]
    if answer.get("expires_in"):
        record["expires_at"] = now + float(answer["expires_in"])
    else:
        record["expires_at"] = now + SESSION_SPAN
    return record


def token_fresh(record: dict, now: float) -> bool:
    return float(record.get("expires_at") or 0) > now + 60
