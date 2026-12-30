"""Ask GitHub what a user token attests: the App that
minted it, and the login it stands for.

The two checks stand apart (GR #2743's settlement,
GR #2766's build). The App check — ``attest`` — reads
the token against the one signal App and names the
login the token attests, whoever that login is; the
identity check is the caller's, against the recorded
login of the row the presentation stands for. The
owner's form — ``verify`` — stands for the owner gate
(GR #2338): the token is the owner's own, minted by
the signal App."""
from __future__ import annotations

import base64
import json
import urllib.parse
import urllib.request

API = "https://api.github.com"


def attest(entry: dict, token: str, opener=None) -> str | None:
    """The login ``token`` attests, where the token was
    minted by the signal App named in ``entry`` — or
    None where the token is not that App's, or attests
    no login. The App check alone: whose login it must
    be is the identity check, the caller's to make
    against the row the presentation stands for."""
    if not token.startswith("ghu_"):
        return None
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
        return None
    if not isinstance(answer, dict):
        return None
    app = (answer.get("app") or {}).get("client_id")
    login = str((answer.get("user") or {}).get("login") or "")
    return login if app == client_id and login else None


def verify(entry: dict, token: str, opener=None) -> bool:
    """The token is the owner's, minted by the signal
    App — the owner gate's attestation (GR #2338),
    standing on the App check with the entry's owner
    as the login it must attest."""
    login = attest(entry, token, opener)
    return bool(login) and login.lower() == str(entry["owner"]).lower()
