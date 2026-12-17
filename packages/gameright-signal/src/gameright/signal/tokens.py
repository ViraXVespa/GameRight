"""Per-agent publish tokens (§13 item 1's authentication half):
hashes at rest in a deployment-private JSON file (mode 0600);
the token itself is shown once, at issue time, and never stored.
Verification is constant-time. Split from journal.py at the file
cap — authentication is its own joint, not the journal's.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path


class TokenStore:
    """Per-agent publish tokens (§13 item 1): hashes at rest in a
    deployment-private JSON file; the token itself is shown once, at
    issue time, and never stored."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._agents: dict[str, str] = {}
        if self.path.is_file():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._agents = dict(data.get("agents", {}))

    @staticmethod
    def _hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"agents": self._agents}, indent=2, sort_keys=True), encoding="utf-8")
        os.chmod(tmp, 0o600)
        tmp.replace(self.path)

    def issue(self, agent: str) -> str:
        token = secrets.token_urlsafe(32)
        self._agents[agent] = self._hash(token)
        self._save()
        return token

    def verify(self, token: str) -> str | None:
        digest = self._hash(token)
        for agent, stored in self._agents.items():
            if hmac.compare_digest(digest, stored):
                return agent
        return None

    def revoke(self, agent: str) -> bool:
        if agent in self._agents:
            del self._agents[agent]
            self._save()
            return True
        return False

    def agents(self) -> list[str]:
        return sorted(self._agents)
