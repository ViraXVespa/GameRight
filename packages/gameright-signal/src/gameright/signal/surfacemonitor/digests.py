from __future__ import annotations
import datetime
import json
import re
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


def _arguments_of(item: dict) -> dict:
    """A function call's arguments as an object: a JSON
    string parsed; anything else stands as no arguments."""
    args = item.get("arguments")
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = {}
    return args if isinstance(args, dict) else {}


def _call_digest(item: dict) -> str:
    """The salient argument of a function call, as text:
    the call's arguments read for the first of the digest
    keys that carries text — for a spawn, its brief's
    text item over its message, by the session source's
    stated extraction."""
    args = _arguments_of(item)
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


#: The argument keys a path-stating display rule reads,
#: in the order it tries them: the file tools across the
#: surfaces state the path they act on under one of
#: these (`target_file` is the standing specimen's key —
#: no digest key named it, and the call stated its name
#: alone until the rule did).
_PATH_KEYS = ("target_file", "path", "file")


#: The per-tool display forms (GR #2422, slice D): tool
#: name -> (the verb the line states, the argument keys
#: it reads, the shape the screened argument takes —
#: "file" states the argument's filename, "text" states
#: the argument as it stands). A read states
#: `read {filename}`; a search states its query as the
#: call's statement. The exec family stands apart below:
#: its form states the command's head, no verb. A tool
#: no rule names keeps the generic form — the tool's
#: name and its screened digest.
_STATEMENT_FORMS = {
    "read": ("read", _PATH_KEYS, "file"),
    "read_file": ("read", _PATH_KEYS, "file"),
    "muse.read": ("read", _PATH_KEYS, "file"),
    "write": ("write", _PATH_KEYS, "file"),
    "muse.write": ("write", _PATH_KEYS, "file"),
    "search_replace": ("edit", _PATH_KEYS, "file"),
    "muse.edit": ("edit", _PATH_KEYS, "file"),
    "list_dir": ("list", _PATH_KEYS, "file"),
    "grep": ("grep", ("pattern", "query"), "text"),
    "search_tool": ("search", ("query", "pattern"), "text"),
}


#: The exec family's names across the surfaces: its
#: display form states the call's command's head.
_EXEC_FORMS = ("exec", "muse.exec", "run_terminal_command")


#: An exec head's word bound: the head states the act at
#: a glance, and a segment running longer is cut at it.
_HEAD_WORDS = 10


_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def _stated_argument(item: dict, keys) -> str:
    """The argument a display rule names: the first of
    its keys carrying text in the call's arguments."""
    args = _arguments_of(item)
    for key in keys:
        value = args.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def _command_argument(item: dict) -> str:
    """An exec call's command as text: a string as it
    stands; an argv list joined by its spaces."""
    value = _arguments_of(item).get("command")
    if isinstance(value, str):
        return value
    if isinstance(value, list) and value and all(
            isinstance(part, str) for part in value):
        return " ".join(value)
    return ""


def _filename_of(path: str) -> str:
    """A path's filename: its last segment over either
    separator, a trailing separator passed over."""
    return path.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]


def _segments(command: str) -> list[str]:
    """A command line's segments: split at the shell
    separators standing outside quotes (`&&`, `||`,
    `;`, `|`, `>`, `<`, and a background `&` after
    text), quote state and escapes tracked as the scan
    walks — a separator inside quotes is the command's
    text, not a cut."""
    segments: list[str] = []
    buf: list[str] = []
    quote = ""
    i = 0
    while i < len(command):
        ch = command[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < len(command):
                buf.append(command[i + 1])
                i += 1
            elif ch == quote:
                quote = ""
            i += 1
            continue
        if ch == "\\" and i + 1 < len(command):
            buf.append(ch)
            buf.append(command[i + 1])
            i += 2
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        pair = command[i:i + 2]
        if pair in ("&&", "||"):
            segments.append("".join(buf))
            buf = []
            i += 2
            continue
        if ch in ";|><" or (ch == "&" and "".join(buf).strip()):
            segments.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    segments.append("".join(buf))
    return [segment.strip() for segment in segments]


def _command_head(command: str) -> str:
    """A command's head in short form: the first segment
    carrying the act — a leading `cd` segment passed
    over, leading variable assignments in the chosen
    segment passed over — cut at the head's word bound
    where the segment runs longer. A command standing
    as navigation alone states itself."""
    segments = [segment for segment in _segments(command) if segment]
    if not segments:
        return ""
    chosen = segments[0]
    for segment in segments:
        words = segment.split()
        if words and words[0] == "cd" and len(words) <= 2:
            continue
        chosen = segment
        break
    words = chosen.split()
    lead = 0
    while lead < len(words) - 1 and _ASSIGNMENT.match(words[lead]):
        lead += 1
    return " ".join(words[lead:][:_HEAD_WORDS])


def _display_form(item: dict, name: str) -> str | None:
    """The per-tool display form of a call, or None where
    no rule names the tool or the rule's argument does
    not stand — the generic form decides there. Where
    the rule's argument stands but the screen withholds
    it, the withholding sentence stands, in the standing
    form: a withheld call stays name-alone under every
    form, the withholding stated, by design."""
    if name in _EXEC_FORMS:
        raw = _command_argument(item)
        if not raw.strip():
            return None
        digest = _screen_digest(raw)
        if not digest:
            return f"{name} — detail withheld by the reader screen"
        return _command_head(digest)
    form = _STATEMENT_FORMS.get(name)
    if form is None:
        return None
    verb, keys, shape = form
    raw = _stated_argument(item, keys)
    if not raw:
        return None
    digest = _screen_digest(raw)
    if not digest:
        return f"{name} — detail withheld by the reader screen"
    if shape == "file":
        filename = _filename_of(digest)
        if not filename:
            return None
        return f"{verb} {filename}"
    return f"{verb} {digest}"


def activity_summary(item: dict) -> str | None:
    """The readable line one function call states, or None
    where the item carries no call name: the per-tool
    display form where a rule names the tool; otherwise
    the tool's name, and its screened digest where one
    stands — a digest the screen withholds leaves the
    tool's name with the withholding stated; a call
    carrying no digestible argument states its name
    alone."""
    name = item.get("name")
    if not isinstance(name, str) or not name:
        return None
    form = _display_form(item, name)
    if form is not None:
        return form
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
