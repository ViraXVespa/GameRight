"""Verify a Grok Build agent's OIDC identity token."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import threading
import time
import urllib.request

ISSUER = "https://api.cursor.com"
JWKS_URL = ISSUER + "/keys"
SKEW = 30
_SHA256_INFO = bytes.fromhex("3031300d060960864801650304020105000420")


def _b64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _int(text: str) -> int:
    return int.from_bytes(_b64(text), "big")


def rs256(signing_input: bytes, signature: bytes, n: int, e: int) -> bool:
    size = (n.bit_length() + 7) // 8
    if n.bit_length() < 2048 or len(signature) != size:
        return False
    value = int.from_bytes(signature, "big")
    if value >= n:
        return False
    digest = _SHA256_INFO + hashlib.sha256(signing_input).digest()
    expected = b"\x00\x01" + b"\xff" * (size - len(digest) - 3) + b"\x00" + digest
    return hmac.compare_digest(pow(value, e, n).to_bytes(size, "big"), expected)


class KeySet:
    def __init__(self, *, opener=None, clock=time.time):
        self._opener, self._clock = opener, clock
        self._keys: dict = {}
        self._fetched = 0.0
        self._lock = threading.Lock()

    def get(self, kid: str):
        with self._lock:
            now = self._clock()
            stale = now - self._fetched > 3600
            unknown = kid not in self._keys and now - self._fetched > 60
            if stale or unknown:
                self._fetched = now
                request = urllib.request.Request(JWKS_URL, headers={"User-Agent": "gameright-signal"})
                try:
                    with (self._opener or urllib.request.urlopen)(request, timeout=10) as response:
                        keys = json.loads(response.read().decode("utf-8")).get("keys") or []
                    self._keys = {k["kid"]: (_int(k["n"]), _int(k["e"]))
                                  for k in keys if k.get("kty") == "RSA" and k.get("kid")}
                except (OSError, ValueError, KeyError, TypeError, AttributeError):
                    pass
            return self._keys.get(kid)


def claims_of(token: str) -> dict:
    return json.loads(_b64(token.split(".")[1]))


def recordable(token: str, keys: KeySet, now: float) -> dict | None:
    """The claims a first verified presentation records
    (GR #2406): the token's subject, audience and
    repositories when the token verifies on its own proof —
    its signature, its issuer, a managed agent runtime and
    its lifetime — before any row's recorded claims stand
    to check it against. None when it does not verify, or
    carries no subject, audience or repositories to
    record."""
    try:
        head, body, sig = token.split(".")
        header = json.loads(_b64(head))
        if header.get("alg") != "RS256":
            return None
        key = keys.get(str(header.get("kid") or ""))
        if key is None or not rs256(f"{head}.{body}".encode("ascii"), _b64(sig), *key):
            return None
        claims = json.loads(_b64(body))
        exp = float(claims["exp"])
        nbf = float(claims.get("nbf", claims.get("iat", 0)))
        repos = claims.get("repo_urls")
        subject = claims.get("sub")
        audience = claims.get("aud")
        ok = (claims.get("iss") == ISSUER
              and claims.get("agent_runtime") == "managed"
              and nbf - SKEW <= now < exp
              and isinstance(subject, str) and bool(subject)
              and isinstance(audience, str) and bool(audience)
              and isinstance(repos, list) and bool(repos)
              and all(isinstance(r, str) and r for r in repos))
        if not ok:
            return None
        return {"subject": subject, "audience": audience, "repos": list(repos)}
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError):
        return None


def verify(entry: dict, token: str, keys: KeySet, now: float) -> float:
    """The token's expiry when it verifies this entry, else 0."""
    try:
        head, body, sig = token.split(".")
        header = json.loads(_b64(head))
        if header.get("alg") != "RS256":
            return 0
        key = keys.get(str(header.get("kid") or ""))
        if key is None or not rs256(f"{head}.{body}".encode("ascii"), _b64(sig), *key):
            return 0
        claims = json.loads(_b64(body))
        exp = float(claims["exp"])
        nbf = float(claims.get("nbf", claims.get("iat", 0)))
        repos = claims.get("repo_urls")
        allowed = set(entry["repos"])
        ok = (claims.get("iss") == ISSUER
              and claims.get("aud") == entry["audience"]
              and claims.get("sub") == entry["subject"]
              and claims.get("agent_runtime") == "managed"
              and nbf - SKEW <= now < exp
              and isinstance(repos, list) and repos and set(repos) <= allowed)
        return exp if ok else 0
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError):
        return 0
