"""The route to the serve: how a reader on this
machine reaches the surface's configured serve.

The serve stands on the fleet's tailnet under its
MagicDNS name, and the public funnel fronts that
name for the page. A reader standing where the
runtime's proxy stands between it and the open
internet reaches the funnel through the proxy's
general port — a carriage that closes mid-body
on the serve's larger answers (GR #3112: the
state document truncated at the asking, again
and again, while the serve's own answer stood
whole at its source, the same proxy carried
other upstreams whole, and the tailnet carriage
delivered the document whole ten times in ten).

The runtime's proxy carries a second port for
the tailnet itself: the same proxy address at
the tailnet port reaches the name over the
tailnet, answered by the serve machine's own
listener. This module derives that route at the
asking. Where the environment names the runtime
proxy at its general port and the target's host
is a tailnet name, the request travels the
tailnet port; everywhere else — no proxy named,
a proxy in any other form, a target that is not
a tailnet name — the standing default opener
answers, exactly as it always has. No address
stands written here: the proxy's address is read
from the environment at the asking, and only
its port is the runtime's stated pair.
"""
from __future__ import annotations

import os
import urllib.parse
import urllib.request

#: The runtime proxy's stated pair: the general
#: port, through which ordinary traffic leaves,
#: and the tailnet port, through which the same
#: proxy reaches the fleet's own machines.
GENERAL_PORT = 3128
TAILNET_PORT = 3130

#: A tailnet name's suffix (MagicDNS): the serve
#: a surface configuration names stands under it,
#: and so does every machine on the fleet.
TAILNET_SUFFIX = ".ts.net"


def tunnel_proxy(env: dict | None = None) -> str | None:
    """The tailnet form of the standing runtime
    proxy: its address read from the environment,
    its port set to the tailnet port. None where
    the environment names no proxy in the runtime
    form (no proxy at all, or a proxy standing at
    any other port) — the derivation claims only
    the one standing form it can name whole."""
    env = os.environ if env is None else env
    raw = env.get("HTTPS_PROXY") or env.get("https_proxy") or ""
    if not raw.strip():
        return None
    parts = urllib.parse.urlsplit(raw.strip())
    if parts.scheme not in ("http", "https"):
        return None
    if not parts.hostname or parts.port != GENERAL_PORT:
        return None
    authority = ""
    if parts.username:
        authority = parts.username
        if parts.password:
            authority += ":" + parts.password
        authority += "@"
    host = parts.hostname
    if ":" in host:
        host = f"[{host}]"
    return f"{parts.scheme}://{authority}{host}:{TAILNET_PORT}"


def route_for(url: str, env: dict | None = None) -> str | None:
    """The proxy a request for `url` travels, or
    None for the standing default route: the
    tailnet route stands only for a tailnet
    name's serve, and only where the environment
    names the runtime proxy to derive it from."""
    host = urllib.parse.urlsplit(url).hostname or ""
    if not host.endswith(TAILNET_SUFFIX):
        return None
    return tunnel_proxy(env)


def opener_for(url: str, env: dict | None = None):
    """The opener a serve request opens with: a
    tailnet-routed opener where `route_for`
    derives the route, and urllib's own urlopen
    everywhere else — the identical callable the
    readers stood on before this route existed,
    so a reader whose serve stands anywhere else
    (the serve machine itself, a scratch serve, a
    test's fake) is untouched."""
    proxy = route_for(url, env)
    if proxy is None:
        return urllib.request.urlopen
    handler = urllib.request.ProxyHandler(
        {"http": proxy, "https": proxy})
    return urllib.request.build_opener(handler).open
