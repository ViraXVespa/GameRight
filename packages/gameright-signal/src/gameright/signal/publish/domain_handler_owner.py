from __future__ import annotations
import json

from ..ownerauth import derive_home
from ..ownerauth.gate import GateRefused
from .receipts import PAGE_ORIGIN

SESSION_COOKIE = "gameright_owner_session"
PENDING_COOKIE = "gameright_owner_pending"
_OWNER_PATHS = ("/auth/device/start", "/auth/device/poll", "/auth/session",
                "/auth/logout", "/intake/notes")
_COOKIE_TAIL = "; HttpOnly; Secure; SameSite=None; Path=/"


def _cookie(name: str, value: str, max_age: int) -> str:
    return f"{name}={value}{_COOKIE_TAIL}; Max-Age={max_age}"


class DomainHandlerOwner:
    """The owner gate's routes (GR #2338), standing in
    front of the domain handler's own: the device-flow
    login, the session read, and the intake write and
    read the session gates.

    The gated surfaces refuse the unauthenticated in
    the serve's standing form. What stays public stays
    as it stood — ``/state``'s public shape and
    ``/pr-verdict`` are not gated by this act: the card
    gates the owner's writes, and names no gating of
    the standing public read. The answers to the page
    carry its origin and admit its credentials: the
    session cookie is the page's to present."""

    # -- plumbing -----------------------------------------------------

    def _cookies(self) -> dict:
        out = {}
        for part in (self.headers.get("Cookie") or "").split(";"):
            name, _, value = part.strip().partition("=")
            if name:
                out[name] = value
        return out

    def _send_owner(self, code: int, payload: dict, cookies=()) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", PAGE_ORIGIN)
        self.send_header("Access-Control-Allow-Credentials", "true")
        for cookie in cookies:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def _owner_options(self) -> bool:
        """The preflight for the gate's own routes,
        answered with the page's origin and its
        credentials admitted; every other route's
        preflight stands as it stood."""
        if self.path not in _OWNER_PATHS:
            return False
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", PAGE_ORIGIN)
        self.send_header("Access-Control-Allow-Credentials", "true")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()
        return True

    def _session_owner(self) -> str | None:
        gate = self.__class__._serve.owner_gate
        return gate.session_owner(self._cookies().get(SESSION_COOKIE, ""))

    def _refuse_login(self) -> None:
        self._send_owner(401, {
            "error": "the owner login is required — sign in through "
                     "/auth/device/start"})

    # -- dispatch -------------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802 - the server's own naming
        if self.path == "/auth/session":
            owner = self._session_owner()
            if owner is None:
                self._send_owner(401, {"error": "no owner session stands"})
                return
            self._send_owner(200, {"owner": owner})
            return
        if self.path == "/intake/notes":
            owner = self._session_owner()
            if owner is None:
                self._refuse_login()
                return
            try:
                notes = self.__class__._serve.domain.read_owner_notes()
            except Exception as exc:
                self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                return
            self._send_owner(200, {"notes": [
                {**note, "state": "homed" if note["homed_at"] else "standing"}
                for note in notes]})
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802 - the server's own naming
        gate = self.__class__._serve.owner_gate
        if self.path == "/auth/device/start":
            try:
                public, pending_id = gate.begin()
            except GateRefused as exc:
                self._send_owner(503, {"error": str(exc)})
                return
            self._send_owner(200, public, cookies=(
                _cookie(PENDING_COOKIE, pending_id, 900),))
            return
        if self.path == "/auth/device/poll":
            pending_id = self._cookies().get(PENDING_COOKIE, "")
            if not pending_id:
                self._send_owner(400, {
                    "error": "no device grant stands for this browser — "
                             "begin one at /auth/device/start"})
                return
            try:
                answer = gate.poll(pending_id)
            except GateRefused as exc:
                self._send_owner(503, {"error": str(exc)})
                return
            state = answer["state"]
            if state == "pending":
                self._send_owner(202, {"state": "pending"})
                return
            if state == "signed-in":
                self._send_owner(200, {
                    "state": "signed-in", "owner": answer["owner"],
                }, cookies=(
                    _cookie(SESSION_COOKIE, answer["session_id"], 28800),
                    _cookie(PENDING_COOKIE, "", 0)))
                return
            payload = {"state": state}
            if answer.get("error"):
                payload["error"] = answer["error"]
            self._send_owner(410 if state == "expired" else 401, payload,
                             cookies=(_cookie(PENDING_COOKIE, "", 0),))
            return
        if self.path == "/auth/logout":
            gate.logout(self._cookies().get(SESSION_COOKIE, ""))
            self._send_owner(200, {"ok": True}, cookies=(
                _cookie(SESSION_COOKIE, "", 0),))
            return
        if self.path == "/intake/notes":
            owner = self._session_owner()
            if owner is None:
                self._refuse_login()
                return
            try:
                data = json.loads(self._body() or b"{}")
            except ValueError:
                self._send_owner(400, {"error": "the body must be valid JSON"})
                return
            text = str(data.get("text") or data.get("body") or "").strip()
            if not text:
                self._send_owner(400, {
                    "error": "the note carries no text — pass text, the "
                             "note whole, its marks in its lines"})
                return
            home = derive_home(text, owner=owner,
                               default_repo=f"{owner}/GameRight")
            try:
                note = self.__class__._serve.domain.write_owner_note(
                    owner, text, home)
            except Exception as exc:
                self._send_owner(503, {
                    "error": f"the intake write failed: {exc}"})
                return
            self._send_owner(201, {
                "id": note["id"], "state": "standing",
                "home": {"repo": note["home_repo"],
                         "issue": note["home_issue"],
                         "kind": note["home_kind"]}})
            return
        super().do_POST()
