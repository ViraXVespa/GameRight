"""The deployment's configured surfaces and the check that a
credential belongs to the one a request declares."""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path

from gameright.core.surfacecredential import (
    CLOUD_OIDC, GITHUB_DEVICE, METHODS, SHAPES, check_name, write_private)

from . import github, oidc

FILENAME = "surfaces.json"
CACHE_SECONDS = 300


def check_entry(name: str, entry: dict) -> dict:
    check_name(name)
    if entry.get("shape") not in SHAPES:
        raise ValueError(f"{name}: shape must be one of {', '.join(SHAPES)}")
    if not str(entry.get("desk") or "").strip():
        raise ValueError(f"{name}: a desk is required")
    method = entry.get("credential")
    if method not in METHODS:
        raise ValueError(f"{name}: credential must be one of {', '.join(METHODS)}")
    needed = (("client_id", "client_secret", "owner") if method == GITHUB_DEVICE
              else ("subject", "audience", "repos"))
    missing = [key for key in needed if not entry.get(key)]
    if missing:
        raise ValueError(f"{name}: {method} needs {', '.join(missing)}")
    return entry


class SurfaceRegistry:
    """surfaces.json beside the deployment (mode 0600). It is
    re-read when it changes, so an enrolment or a revocation
    takes effect on the running serve."""

    def __init__(self, path, *, opener=None, clock=time.time):
        self.path = Path(path)
        self._opener = opener
        self._clock = clock
        self._lock = threading.Lock()
        self._stamp = None
        self._surfaces: dict = {}
        self._cache: dict = {}
        self._keys = oidc.KeySet(opener=opener, clock=clock)

    def _load(self) -> dict:
        try:
            stat = self.path.stat()
        except FileNotFoundError:
            self._stamp, self._surfaces, self._cache = None, {}, {}
            return self._surfaces
        stamp = (stat.st_mtime_ns, stat.st_size, stat.st_ino)
        if stamp != self._stamp:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            surfaces = dict(data.get("surfaces") or {})
            for name, entry in surfaces.items():
                check_entry(name, entry)
            self._surfaces, self._stamp, self._cache = surfaces, stamp, {}
        return self._surfaces

    def entries(self) -> dict:
        with self._lock:
            return dict(self._load())

    def enroll(self, name: str, entry: dict) -> None:
        check_entry(name, entry)
        with self._lock:
            surfaces = dict(self._load())
            for other, standing in surfaces.items():
                if other != name and entry.get("client_id") and \
                        standing.get("client_id") == entry["client_id"]:
                    raise ValueError(f"that GitHub App already belongs to {other}; each surface has its own")
            surfaces[name] = entry
            write_private(self.path, {"surfaces": surfaces})

    def revoke(self, name: str) -> bool:
        with self._lock:
            surfaces = dict(self._load())
            if surfaces.pop(name, None) is None:
                return False
            write_private(self.path, {"surfaces": surfaces})
            return True

    def desk(self, name: str) -> str:
        return str(self.entries().get(name, {}).get("desk") or name)

    def verify(self, surface: str, token: str) -> str | None:
        """The declared surface when the credential verifies it."""
        if not surface or not token:
            return None
        with self._lock:
            try:
                entry = self._load().get(surface)
            except (OSError, ValueError):
                return None
            if entry is None:
                return None
            key = (surface, hashlib.sha256(token.encode("utf-8")).hexdigest())
            now = self._clock()
            if self._cache.get(key, 0) > now:
                return surface
        if entry["credential"] == GITHUB_DEVICE:
            until = now + CACHE_SECONDS if github.verify(entry, token, self._opener) else 0
        else:
            until = oidc.verify(entry, token, self._keys, now)
        if until <= now:
            return None
        with self._lock:
            if self._surfaces.get(surface) is entry:
                self._cache = {k: v for k, v in self._cache.items() if v > now}
                self._cache[key] = min(until, now + CACHE_SECONDS)
        return surface
