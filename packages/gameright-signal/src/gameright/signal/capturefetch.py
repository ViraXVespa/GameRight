"""The capture engine's fetches (GR #1238).

The command fetches the page and its feed itself and
hands both to the browser, which drives states, not
networks: a sandboxed browser's own egress is not the
page's property, and a run must not stand or fall on
it.
"""

from __future__ import annotations

import http.client
import urllib.request


def fetch(url: str) -> bytes:
    """One GET through the standard library, which
    honours the host's proxy configuration. A proxied
    read can drop mid-body (the feed is ten megabytes
    through a funnel, and a drop can land kilobytes
    short of whole); a dropped read resumes from the
    bytes already held, by range, six attempts in all,
    before the failure is the caller's."""
    import http.client

    held = b""
    last: Exception | None = None
    for _ in range(6):
        try:
            headers = {"User-Agent":
                       "gameright-signal capture-review"}
            if held:
                headers["Range"] = f"bytes={len(held)}-"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(
                    req, timeout=90) as resp:
                body = resp.read()
            if held and resp.status == 200:
                held = b""  # the range went unhonoured
            return held + body
        except http.client.IncompleteRead as exc:
            held += exc.partial or b""
            last = exc
        except Exception as exc:  # a dropped read retries
            last = exc
    raise last if last is not None else RuntimeError(
        "fetch failed without an error")
