"""The layer's surface rows and the check that a credential
belongs to the surface a request declares."""
from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
from pathlib import Path

from gameright.core.surfacecredential import (
    CLOUD_OIDC, GITHUB_DEVICE, METHODS, SHAPES, check_name, verifier_hash, write_private)

from . import github, oidc

APP_NAME = "gameright-signal"
APP_FILENAME = "gameright-signal-app.json"
SECRET_FILENAME = "gameright-signal.secret"
CACHE_SECONDS = 300
_COLUMNS = ("key", "shape", "desk", "credential", "verifier_hash", "subject", "audience", "repos",
            "confirmed_at", "host")


def app_path(deployment) -> Path:
    return Path(deployment) / APP_FILENAME


def save_app(deployment, client_id: str, client_secret: str, owner: str) -> None:
    if not (client_id and client_secret and owner):
        raise ValueError(f"the {APP_NAME} App needs its client ID, client secret and owner")
    write_private(app_path(deployment),
                  {"client_id": client_id, "client_secret": client_secret, "owner": owner})


def load_app(path: Path) -> dict | None:
    try:
        app = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(app, dict) or not all(app.get(k) for k in ("client_id", "client_secret", "owner")):
        return None
    return app


class SurfaceRows:
    """The ``surfaces`` table, read and written on short-lived
    connections."""

    def __init__(self, connect):
        self._connect = connect

    def _run(self, sql: str, params=(), *, fetch: bool = True):
        db = self._connect()
        try:
            cursor = db.execute(sql, params)
            rows = cursor.fetchall() if fetch else cursor.rowcount
            db.commit()
            return rows
        finally:
            db.close()

    def _select(self, where: str = "", params=()) -> list[dict]:
        rows = self._run(f"SELECT {', '.join(_COLUMNS)}, enrolled_at IS NOT NULL FROM surfaces{where}"
                         " ORDER BY key", params)
        return [dict(zip(_COLUMNS + ("enrolled",), row)) for row in rows]

    def all(self) -> list[dict]:
        return self._select()

    def get(self, key: str) -> dict | None:
        rows = self._select(" WHERE key = %s", (key,))
        return rows[0] if rows else None

    def configure(self, key: str, shape: str, desk: str, credential: str,
                  host: str | None = None) -> None:
        self._run("INSERT INTO surfaces (key, shape, desk, credential, host)"
                  " VALUES (%s, %s, %s, %s, %s)"
                  " ON CONFLICT (key) DO UPDATE SET shape = EXCLUDED.shape, desk = EXCLUDED.desk,"
                  " credential = EXCLUDED.credential, host = EXCLUDED.host,"
                  " verifier_hash = NULL, subject = NULL,"
                  " audience = NULL, repos = '{}', enrolled_at = NULL, confirmed_at = NULL",
                  (key, shape, desk, credential, host), fetch=False)

    def enroll_personas(self, host: str) -> bool:
        """Stamp a host surface's declared persona rows
        enrolled (GR #2271, slice 2): a persona holds no
        binding of its own, and its enrollment completes
        at its host surface's verified presentation — the
        stamp lands only while the host's own row stands
        enrolled, so the act is safe to fire on any
        verified presentation and lands on no other
        ground. A persona row already stamped is left as
        it stands."""
        return self._run(
            "UPDATE surfaces AS persona SET enrolled_at = now()"
            " WHERE persona.host = %s AND persona.shape = 'persona'"
            " AND persona.enrolled_at IS NULL"
            " AND EXISTS (SELECT 1 FROM surfaces AS host_row"
            " WHERE host_row.key = %s"
            " AND host_row.enrolled_at IS NOT NULL)",
            (host, host), fetch=False) > 0

    def confirm(self, key: str) -> bool:
        """Record an operator's confirmation on a row
        standing enrolled (GR #2406): the re-formed
        enroll act's whole substance — the binding stands
        exactly as the surface's verified presentation
        left it, and only an enrolled row takes one."""
        return self._run("UPDATE surfaces SET confirmed_at = now()"
                         " WHERE key = %s AND enrolled_at IS NOT NULL",
                         (key,), fetch=False) > 0

    def enroll_first(self, key: str, *, verifier_hash: str) -> bool:
        """Store a credential row's hash at its first verified
        presentation (GR #2406): the store lands only while the
        row stands unenrolled, so a race's loser stores nothing
        and reads the winner's hash back to be checked against."""
        return self._run("UPDATE surfaces SET verifier_hash = %s, enrolled_at = now()"
                         " WHERE key = %s AND enrolled_at IS NULL",
                         (verifier_hash, key), fetch=False) > 0

    def enroll_first_claims(self, key: str, *, subject: str, audience: str, repos) -> bool:
        """Store an OIDC row's claims at its first verified
        presentation (GR #2406): the store lands only while
        the row stands unenrolled, so a race's loser stores
        nothing and its token is checked against the
        winner's recorded claims."""
        return self._run("UPDATE surfaces SET subject = %s, audience = %s, repos = %s,"
                         " enrolled_at = now() WHERE key = %s AND enrolled_at IS NULL",
                         (subject, audience, list(repos), key), fetch=False) > 0

    def revoke(self, key: str) -> bool:
        gone = self._run("UPDATE surfaces SET verifier_hash = NULL, subject = NULL, audience = NULL,"
                         " repos = '{}', enrolled_at = NULL, confirmed_at = NULL"
                         " WHERE key = %s AND enrolled_at IS NOT NULL",
                         (key,), fetch=False) > 0
        # A host's personas unenrol with it (GR #2271,
        # slice 2): their enrollment stood on the host's
        # presentation, and no presentation stands behind
        # them once the host's binding is cleared. The
        # persona rows themselves stand, declared.
        self._run("UPDATE surfaces SET enrolled_at = NULL, confirmed_at = NULL"
                  " WHERE host = %s AND enrolled_at IS NOT NULL",
                  (key,), fetch=False)
        return gone


class SurfaceRegistry:
    """Verifies a declared surface against the one signal App
    and the surface's row in the layer."""

    def __init__(self, rows, app_file, *, opener=None, clock=time.time):
        self.rows = rows
        self.app_file = Path(app_file)
        self._opener = opener
        self._clock = clock
        self._lock = threading.Lock()
        self._cache: dict = {}
        self._keys = oidc.KeySet(opener=opener, clock=clock)

    def enroll(self, key: str, *, shape: str = "", desk: str = "", credential: str = "",
               host: str = "") -> dict:
        """The host enroll act, re-formed as revocation-and-
        confirmation (GR #2406): it writes no binding.
        Given a configuration (--shape, --desk or
        --credential) it declares the row — configuration
        declares, and the row's enrolment completes at the
        surface's first verified presentation. Given none,
        it records the operator's confirmation on a row
        standing enrolled, the binding unaltered; on a row
        standing unenrolled it enrols nothing by itself.

        A persona declaration (GR #2271, slice 2) names
        its host with --host: the host must stand as a
        row of its own and not itself be a persona, the
        credential defaults to the host's method (the
        presentation form that will enrol the persona),
        and the persona's enrolment completes at the
        host's verified presentation, never at a
        presentation of its own — a persona holds no
        credential to present."""
        check_name(key)
        row = self.rows.get(key)
        if shape or desk or credential or host:
            standing = row or {}
            given_credential = credential
            shape = shape or standing.get("shape", "")
            desk = desk or standing.get("desk", "")
            credential = credential or standing.get("credential", GITHUB_DEVICE)
            if shape not in SHAPES or not desk or credential not in METHODS:
                raise ValueError(f"{key} has no configuration row: give --shape and --desk to add one")
            if shape == "persona":
                host = host or standing.get("host") or ""
                host_row = self.rows.get(host) if host else None
                if host_row is None or host_row.get("shape") == "persona":
                    raise ValueError(
                        f"{key} is declared a persona: --host must name a standing"
                        " surface row of its own, and a persona's host is never"
                        " another persona")
                if not given_credential and not standing.get("credential"):
                    credential = host_row["credential"]
                self.rows.configure(key, shape, desk, credential, host=host)
                return self.rows.get(key)
            if host:
                raise ValueError(
                    f"{key} names a host: only a persona row stands on a host —"
                    " declare --shape persona, or leave the host unnamed")
            self.rows.configure(key, shape, desk, credential)
            return self.rows.get(key)
        if row is None:
            raise ValueError(f"{key} has no configuration row: give --shape and --desk to add one")
        if not row.get("enrolled"):
            raise ValueError(f"{key} stands unenrolled: enroll writes no binding by itself —"
                             " enrolment completes at the surface's first verified presentation")
        self.rows.confirm(key)
        return self.rows.get(key)

    def revoke(self, key: str) -> bool:
        return self.rows.revoke(key)

    def desk(self, key: str) -> str:
        return self.rows.get(key)["desk"]

    def app(self) -> dict | None:
        """The one App's configuration as this serve
        holds it (client ID, secret, owner), or None
        where no App stands configured."""
        return load_app(self.app_file)

    def owner_attested(self, token: str) -> bool:
        """The token is the owner's, minted by the
        signal App — the attestation the owner gate
        (GR #2338) stands its sessions on."""
        return self._owner_attested(token, self._clock())

    def _owner_attested(self, token: str, now: float) -> bool:
        app = load_app(self.app_file)
        if app is None:
            return False
        key = hashlib.sha256(json.dumps([app, token], sort_keys=True).encode("utf-8")).hexdigest()
        with self._lock:
            if self._cache.get(key, 0) > now:
                return True
        if not github.verify(app, token, self._opener):
            return False
        with self._lock:
            self._cache = {k: v for k, v in self._cache.items() if v > now}
            self._cache[key] = now + CACHE_SECONDS
        return True

    def verify(self, surface: str, token: str, verifier: str = "") -> dict | None:
        """The declared surface's row when its credential verifies it."""
        if not surface or not token:
            return None
        now = self._clock()
        method = GITHUB_DEVICE if token.startswith("ghu_") else CLOUD_OIDC
        if method == GITHUB_DEVICE and not self._owner_attested(token, now):
            return None
        if method == CLOUD_OIDC and token.count(".") != 2:
            return None
        try:
            row = self.rows.get(surface)
        except Exception:
            return None
        if row is None or row["credential"] != method:
            return None
        if method == GITHUB_DEVICE:
            if not row.get("enrolled"):
                # Enrolment at first verified presentation
                # (GR #2406): the token stands owner-attested
                # above, and the request presents the verifier
                # only its holder can present — the serve
                # enrols the hash of that very verifier, on the
                # presentation's own proof. A request carrying
                # no verifier enrols nothing.
                if not verifier:
                    return None
                self.rows.enroll_first(surface, verifier_hash=verifier_hash(verifier))
                row = self.rows.get(surface)
                if row is None or not row.get("enrolled"):
                    return None
            ok = bool(verifier) and hmac.compare_digest(verifier_hash(verifier), row["verifier_hash"] or "")
            if ok:
                # The host's verified presentation enrols
                # its declared personas with it (GR #2271,
                # slice 2): they hold no presentation of
                # their own to stand on.
                self.rows.enroll_personas(surface)
            return row if ok else None
        if not row.get("enrolled"):
            # Enrolment at first verified presentation
            # (GR #2406): the token verifies on its own proof
            # — signature, issuer, a managed runtime, its
            # lifetime — and the serve records the subject,
            # audience and repositories it carries. The
            # request then answers under the just-recorded
            # claims, checked by the standing act below like
            # any later one; a token that does not verify, or
            # carries no claims to record, enrols nothing.
            claims = oidc.recordable(token, self._keys, now)
            if claims is None:
                return None
            self.rows.enroll_first_claims(surface, **claims)
            row = self.rows.get(surface)
            if row is None or not row.get("enrolled"):
                return None
        if oidc.verify(row, token, self._keys, now) > now:
            # The host's verified presentation enrols its
            # declared personas with it (GR #2271, slice 2).
            self.rows.enroll_personas(surface)
            return row
        return None
