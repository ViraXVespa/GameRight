"""The owner gate (GR #2338): the device flow driven
against the one signal App, the issued token verified
as the owner's by the surface registry's own
attestation, and the session held by the serve.

The gate is the serve-side half of the page's login.
Its presentation — where the code stands on the page —
is the page course's; this module answers the acts:
begin a grant, poll it, read a session, end one.
"""
from __future__ import annotations

import time

from . import flow
from .sessions import OwnerSessions, token_fresh, token_record


class GateRefused(Exception):
    """The gate cannot stand the act, in plain words."""


class OwnerGate:
    def __init__(self, registry, *, opener=None, clock=time.time):
        self.registry = registry
        self.sessions = OwnerSessions(clock)
        self._opener = opener
        self._clock = clock

    def _app(self) -> dict:
        app = self.registry.app()
        if app is None:
            raise GateRefused(
                "the gameright-signal App is not configured on this "
                "deployment — the owner gate has no App to sign in "
                "against (run `gameright signal surface app`)")
        return app

    def begin(self) -> tuple[dict, str]:
        """Open one device grant. Returns the public
        face (where to go, the code to enter, how long
        it stands) and the pending id the caller's
        cookie carries."""
        app = self._app()
        try:
            grant = flow.start_device(app["client_id"], self._opener)
        except flow.FlowRefused as exc:
            raise GateRefused(str(exc)) from exc
        pending_id = self.sessions.add_pending(grant)
        return ({
            "verification_uri": grant.get(
                "verification_uri", "https://github.com/login/device"),
            "user_code": grant.get("user_code", ""),
            "expires_in": int(grant.get("expires_in") or 900),
            "interval": int(grant.get("interval") or 5),
        }, pending_id)

    def poll(self, pending_id: str) -> dict:
        """One poll of the caller's grant, in the
        grant's own states: ``pending`` (still waiting),
        ``signed-in`` (the session stands; its id
        rides the answer for the caller's cookie),
        ``refused`` (the approval was not the owner's,
        or GitHub refused the grant), ``expired`` (the
        grant ended unapproved)."""
        record = self.sessions.pending(pending_id)
        if record is None:
            return {"state": "expired"}
        now = self._clock()
        if now < record["next_poll_at"]:
            return {"state": "pending"}
        app = self._app()
        try:
            answer = flow.poll_device(
                app["client_id"], record["device_code"], self._opener)
        except flow.FlowRefused as exc:
            raise GateRefused(str(exc)) from exc
        if answer.get("access_token"):
            token = token_record(answer, now)
            if not self.registry.owner_attested(token["access_token"]):
                # The code was approved by someone who
                # is not the owner: the grant dies here
                # and no session stands.
                self.sessions.drop_pending(pending_id)
                return {"state": "refused",
                        "error": "the approval was not the owner's — "
                                 "the gameright-signal App attests only "
                                 "its owner's tokens"}
            session_id = self.sessions.establish(
                pending_id, token, app["owner"])
            return {"state": "signed-in", "owner": app["owner"],
                    "session_id": session_id}
        error = str(answer.get("error") or "")
        if error == "authorization_pending":
            self.sessions.defer_poll(pending_id)
            return {"state": "pending"}
        if error == "slow_down":
            self.sessions.defer_poll(pending_id, slow_down=True)
            return {"state": "pending"}
        self.sessions.drop_pending(pending_id)
        if error == "expired_token":
            return {"state": "expired"}
        return {"state": "refused",
                "error": "GitHub refused the grant: "
                         + str(answer.get("error_description")
                               or error or "unnamed")}

    def session_owner(self, session_id: str) -> str | None:
        """The owner a session stands for, or None: no
        such session, or its token ended and could not
        be renewed. Renewal rides the refresh token
        under the App's secret, read from the
        deployment's own configuration."""
        record = self.sessions.session(session_id)
        if record is None:
            return None
        token = record["token"]
        if token_fresh(token, self._clock()):
            return record["owner"]
        refresh = token.get("refresh_token")
        if not refresh:
            self.sessions.drop(session_id)
            return None
        app = self._app()
        try:
            answer = flow.refresh(
                app["client_id"], app["client_secret"], refresh,
                self._opener)
        except flow.FlowRefused:
            self.sessions.drop(session_id)
            return None
        if not answer.get("access_token") or not self.registry.owner_attested(
                answer["access_token"]):
            self.sessions.drop(session_id)
            return None
        renewed = token_record(answer, self._clock())
        if not renewed.get("refresh_token"):
            renewed["refresh_token"] = refresh
        self.sessions.replace_token(session_id, renewed)
        return record["owner"]

    def logout(self, session_id: str) -> None:
        self.sessions.drop(session_id)
