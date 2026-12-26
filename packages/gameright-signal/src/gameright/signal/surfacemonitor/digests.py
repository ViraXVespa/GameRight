from __future__ import annotations
import datetime
import json
import unicodedata
# The session source's stated forms, shared by import so
# the Monitor's read of a transcript is the source's read:
# the spawn join's brief extraction, the handoff header's
# three fields, and reader-screen-v1's trip.
from ..runtime_source import (
    _KEY_PREFIX,
    _LONG_RUN,
    _SECRET_VALUE,
    _brief_text_of,
    _parse_handoff,
)


_TYPE_ORDER = {"worker.started": 0, "worker.finished": 1,
               "worker.activity": 2, "worker.screen": 3}


#: The digest's cap, the reader screen's own: a digest over
#: it yields the tool's name alone.
_DIGEST_CAP = 120


#: The arguments a call's digest reads, in the order it
#: tries them: the first that carries text states the call.
_DIGEST_KEYS = ("command", "path", "file", "query", "pattern",
                "url", "text", "message", "prompt")


def _epoch_of(ts) -> float | None:
    if not ts:
        return None
    try:
        return datetime.datetime.fromisoformat(str(ts)).timestamp()
    except (TypeError, ValueError):
        return None


def _screen_digest(text: str) -> str:
    """A call argument's first substantive line, screened:
    control and format characters stripped, whitespace
    collapsed, and \"\" where the screen trips or the cap
    falls — the withholding is the summary's to state, at
    the derivation, never a hole in the text."""
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        screened = "".join(
            ch for ch in line
            if unicodedata.category(ch) not in ("Cf", "Cc"))
        screened = " ".join(screened.split())
        if not screened:
            continue
        if (_SECRET_VALUE.search(screened) or _LONG_RUN.search(screened)
                or _KEY_PREFIX.search(screened)):
            return ""
        if len(screened) > _DIGEST_CAP:
            return ""
        return screened
    return ""


def _call_digest(item: dict) -> str:
    """The salient argument of a function call, as text:
    the call's arguments (a JSON string or an object) read
    for the first of the digest keys that carries text —
    for a spawn, its brief's text item over its message,
    by the session source's stated extraction."""
    args = item.get("arguments")
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = {}
    if not isinstance(args, dict):
        return ""
    if item.get("name") == "subagent.spawn":
        return _brief_text_of(item)
    for key in _DIGEST_KEYS:
        value = args.get(key)
        if isinstance(value, str) and value.strip():
            return value
    items = args.get("items")
    if isinstance(items, list):
        for entry in items:
            if isinstance(entry, dict) and isinstance(entry.get("text"), str) \
                    and entry["text"].strip():
                return entry["text"]
    return ""


def activity_summary(item: dict) -> str | None:
    """The readable line one function call states, or None
    where the item carries no call name: the tool's name,
    and its screened digest where one stands — a digest
    the screen withholds leaves the tool's name with the
    withholding stated; a call carrying no digestible
    argument states its name alone."""
    name = item.get("name")
    if not isinstance(name, str) or not name:
        return None
    raw = _call_digest(item)
    if not raw:
        return name
    digest = _screen_digest(raw)
    if not digest:
        return f"{name} — detail withheld by the reader screen"
    return f"{name}: {digest}"


class _Session:
    """One transcript's accumulated read in the Monitor's
    scaffolding: its birth, its join, its label, its last
    own item, the finish its parent's handoff states, and
    the activity its own calls state. Raw arguments never
    persist here — a pending spawn keeps only its brief's
    text, and only until its output joins."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.created_at: float | None = None
        self.parent = ""
        self.label = ""
        self.last_item_at = 0.0
        self.finish: dict | None = None  # {status, completed_at}
        self.pending_spawns: dict[str, str] = {}  # call_id -> brief
        # seq key -> (occurred_at, summary): the session's
        # own calls, kept until they derive (a call read
        # before its session's join derives when the join
        # stands) and marked derived in the Monitor's set.
        self.calls: dict[str, tuple[float, str]] = {}
