"""GitHub's sign-in flows, the owner gate's client
acts (GR #2338): the device flow (start a grant, poll
it to its token), the web flow (the authorize address,
the code's exchange), and a session's refresh.

The endpoints are core's standing constants — the
same ones the surfaces' device sign-in rides
(``gameright.core.surfacecredential``). The flow
carries no state: the gate's session store holds the
grant, the state and the token; this module only
asks GitHub.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

from gameright.core.surfacecredential import (
    ACCESS_TOKEN_URL, AUTHORIZE_URL, DEVICE_CODE_URL)


class FlowRefused(Exception):
    """GitHub refused the act, in the platform's own
    words carried plainly."""


def _post_form(url: str, fields: dict, opener=None) -> dict:
    request = urllib.request.Request(
        url, data=urllib.parse.urlencode(fields).encode("ascii"),
        headers={"Accept": "application/json",
                 "User-Agent": "gameright-signal"},
        method="POST")
    try:
        with (opener or urllib.request.urlopen)(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise FlowRefused(f"GitHub did not answer {url}: {exc}") from exc


def start_device(client_id: str, opener=None) -> dict:
    """Open one device grant for the signal App. The
    ``offline_access`` scope is the surfaces' own: it
    is what earns the refresh token a held session
    renews itself with."""
    answer = _post_form(DEVICE_CODE_URL, {
        "client_id": client_id, "scope": "offline_access"}, opener)
    if not answer.get("device_code"):
        raise FlowRefused(
            "GitHub refused the device sign-in: "
            + str(answer.get("error_description") or answer.get("error")
                  or "empty answer"))
    return answer


def poll_device(client_id: str, device_code: str, opener=None) -> dict:
    """One poll of a standing grant. The answer stands
    as GitHub states it — ``authorization_pending`` and
    ``slow_down`` are the waiting answers; an
    ``access_token`` is the grant kept; any other
    ``error`` is the grant's end, named by the caller."""
    return _post_form(ACCESS_TOKEN_URL, {
        "client_id": client_id, "device_code": device_code,
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code"}, opener)


def authorize_url(client_id: str, state: str) -> str:
    """The browser's road to GitHub for the web flow:
    the App's client id, the caller's state nonce, and
    the ``offline_access`` scope the device flow asks
    for — the same scope, so the token either flow
    earns carries the refresh token a held session
    renews itself with. No redirect address rides the
    URL: GitHub sends the browser to the App's one
    registered callback."""
    return AUTHORIZE_URL + "?" + urllib.parse.urlencode({
        "client_id": client_id, "scope": "offline_access",
        "state": state})


def exchange_code(client_id: str, client_secret: str, code: str,
                  opener=None) -> dict:
    """Trade one web-flow authorization code for its
    token at the standing token endpoint, under the
    App's secret — the secret enters only here, from
    the gate's own configuration. The answer stands
    as GitHub states it: an ``access_token`` is the
    flow kept; any ``error`` is its end, named by
    the caller."""
    return _post_form(ACCESS_TOKEN_URL, {
        "client_id": client_id, "client_secret": client_secret,
        "code": code}, opener)


def refresh(client_id: str, client_secret: str, refresh_token: str,
            opener=None) -> dict:
    """Renew a session's token from its refresh token.
    A refresh token works once; the gate holds the
    session under its lock while it renews."""
    return _post_form(ACCESS_TOKEN_URL, {
        "client_id": client_id, "client_secret": client_secret,
        "grant_type": "refresh_token", "refresh_token": refresh_token},
        opener)
