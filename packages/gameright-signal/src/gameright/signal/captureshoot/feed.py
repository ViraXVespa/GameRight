from __future__ import annotations
import json
import re
import urllib.parse


_SLUG = re.compile(r"[^a-z0-9]+")


_JOURNAL = re.compile(rb'JOURNAL_URL\s*=\s*"([^"]+)"')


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


def _as_int(value: object) -> int | None:
    if type(value) is not int:
        return None
    return value


def _query_int(query: dict, name: str) -> int | None:
    values = query.get(name) if query else None
    if not values:
        return None
    raw = values[0] if isinstance(values, (list, tuple)) else values
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def feed_request(url: str, journal_url: str) -> bool:
    """True when ``url`` is the captured journal, query aside."""
    if not url or not journal_url:
        return False
    bare = url.split("#", 1)[0].split("?", 1)[0]
    return bare == journal_url


def _newest(rows: list, limit: int) -> list:
    if limit <= 0:
        return []
    return rows[-limit:]


def slice_captured_feed(body: bytes, query: dict | None) -> bytes:
    """The staged feed forms, answered from one captured feed.

    ``?limit=K`` is the newest K events. ``?before_seq=N&limit=K``
    is the K newest with seq below N. ``?from_seq=N`` is the
    events after N. A ``wait`` on that form is ignored: the
    snapshot has no later append, and the answer returns at
    once. The bare URL is the captured feed whole. ``latest``
    stays the captured head.
    """
    raw = body.decode() if isinstance(body, bytes) else body
    feed = json.loads(raw)
    events = list(feed.get("events") or [])
    numbered: list[tuple[int, dict, int]] = []
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            continue
        seq = _as_int(event.get("seq"))
        if seq is None:
            continue
        numbered.append((index, event, seq))
    latest = _as_int(feed.get("latest"))
    if latest is None:
        latest = max((seq for _, _, seq in numbered), default=0)
    query = query or {}
    from_seq = _query_int(query, "from_seq")
    before = _query_int(query, "before_seq")
    limit = _query_int(query, "limit")
    if from_seq is not None:
        chosen = [event for _, event, seq in numbered if seq > from_seq]
    elif before is not None and limit:
        below = [row for row in numbered if row[2] < before]
        below.sort(key=lambda row: row[2])
        picked = _newest(below, limit)
        picked.sort(key=lambda row: row[0])
        chosen = [event for _, event, _ in picked]
    elif limit:
        ordered = sorted(numbered, key=lambda row: row[2])
        picked = _newest(ordered, limit)
        picked.sort(key=lambda row: row[0])
        chosen = [event for _, event, _ in picked]
    else:
        chosen = list(events)
    out = dict(feed)
    out["events"] = chosen
    out["latest"] = latest
    return json.dumps(out).encode()


def answer_captured_feed(body: bytes, url: str,
                         journal_url: str) -> bytes | None:
    """The body a journal request is fulfilled with, or None
    when the request is not the captured feed."""
    if not feed_request(url, journal_url):
        return None
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    return slice_captured_feed(body, query)
