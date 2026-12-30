from __future__ import annotations
import re


_STATE = re.compile(rb'STATE_URL\s*=\s*"([^"]+)"')


INSTALL = (
    "Install the capture extra into the Python running "
    "gameright, then fetch its Chromium: "
    "`python3 -m playwright install chromium`."
)


def playwright_ready() -> bool:
    """True when the engine's module imports in this
    Python."""
    try:
        import playwright  # noqa: F401
    except ImportError:
        return False
    return True


class ShootError(Exception):
    """The engine cannot capture: the caller's refusal
    text."""


def state_request(url: str, state_url: str) -> bool:
    """True when ``url`` is the page's state route, query
    aside."""
    if not url or not state_url:
        return False
    bare = url.split("#", 1)[0].split("?", 1)[0]
    return bare == state_url


def answer_captured_state(body: bytes, url: str,
                          state_url: str) -> bytes | None:
    """The body a state-route request is fulfilled with,
    or None when the request is not the captured
    document's route.

    The captured document answers whole, whatever the
    ask's query: the page's standing lives read the
    document by its shape — the domain life's asks are
    bare, and the state form's asks (an initial slice,
    a patch after a cursor) are answered by the whole
    document as the page's own contract provides (an
    answer with no initial mark is the whole record).
    One captured document across the set's views is
    what makes the set one moment.
    """
    if not state_request(url, state_url):
        return None
    return body
