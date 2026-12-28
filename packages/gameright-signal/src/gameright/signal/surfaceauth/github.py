"""Ask GitHub whether a user token is the owner's, minted by the signal App."""
from __future__ import annotations

import base64
import json
import urllib.parse
import urllib.request

API = "https://api.github.com"


def verify(entry: dict, token: str, opener=None) -> bool:
    if not token.startswith("ghu_"):
        return False
    client_id = entry["client_id"]
    basic = base64.b64encode(f"{client_id}:{entry['client_secret']}".encode("utf-8")).decode("ascii")
    request = urllib.request.Request(
        f"{API}/applications/{urllib.parse.quote(client_id, safe='')}/token",
        data=json.dumps({"access_token": token}).encode("utf-8"),
        headers={"Authorization": f"Basic {basic}",
                 "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json",
                 "User-Agent": "gameright-signal"},
        method="POST")
    try:
        with (opener or urllib.request.urlopen)(request, timeout=10) as response:
            answer = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(answer, dict):
        return False
    app = (answer.get("app") or {}).get("client_id")
    login = str((answer.get("user") or {}).get("login") or "")
    return app == client_id and bool(login) and login.lower() == str(entry["owner"]).lower()
