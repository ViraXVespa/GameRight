from __future__ import annotations
import json
import re
import unicodedata


_HEADING_LINE = re.compile(r"^#{1,6}\s+(.*\S)\s*$")


_DISPATCH_PREFIX = re.compile(r"^(?:TASK:\s*|\[Subagent Task\]\s*:?\s*)")


_LABEL_BOUNDARIES = ("—", ";", ":", ",")


_LABEL_MIN_WORDS = 3


_LABEL_CAP = 120


# reader-screen-v1's trip, over the candidate line whole.
_SECRET_VALUE = re.compile(
    r"(?i)\b(token|secret|password|passwd|api[-_ ]?key|authorization"
    r"|bearer|credential)\b\s*[:=]\s*[A-Za-z0-9_\-./+]{8,}")


_LONG_RUN = re.compile(r"\b[A-Za-z0-9+=_-]{40,}\b")


_KEY_PREFIX = re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{8,}"
                         r"|\bsk-[A-Za-z0-9]{8,}")


def _brief_text_of(call_item: dict) -> str:
    """The spawn call's own task text: the text item of its
    ``items`` where one stands (the spawn form states
    items over message), else its ``message``."""
    args = call_item.get("arguments")
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except Exception:
            args = {}
    if not isinstance(args, dict):
        return ""
    items = args.get("items")
    if isinstance(items, list):
        for entry in items:
            if isinstance(entry, dict) and entry.get("type") == "text":
                text = entry.get("text")
                if isinstance(text, str) and text.strip():
                    return text
    message = args.get("message")
    return message if isinstance(message, str) else ""


def _label_candidate(brief: str) -> str:
    """The brief's first heading or substantive line. Blank
    lines are skipped; a heading yields its heading text; a
    leading dispatch prefix is scaffolding, and a line the
    prefix exhausts yields to the next line."""
    for raw in brief.splitlines():
        line = raw.strip()
        if not line:
            continue
        heading = _HEADING_LINE.match(line)
        if heading:
            return heading.group(1).strip()
        candidate = _DISPATCH_PREFIX.sub("", line).strip()
        if candidate:
            return candidate
    return ""


def _clause_cut(line: str) -> str:
    """The line at its first clause boundary: the first
    boundary mark at parenthesis depth zero whose prefix
    carries at least the fragment floor. A colon flanked by
    digits is a time, not a clause. No fitting boundary: the
    line stands whole."""
    depth = 0
    for index, char in enumerate(line):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth = max(0, depth - 1)
        elif char in _LABEL_BOUNDARIES and depth == 0:
            if char == ":" and 0 < index < len(line) - 1 \
                    and line[index - 1].isdigit() \
                    and line[index + 1].isdigit():
                continue
            prefix = line[:index].rstrip()
            if len(prefix.split()) >= _LABEL_MIN_WORDS:
                return prefix
    return line


def derive_label(brief: str) -> str:
    """A worker's work label from its own task brief, or ""
    where the brief states none: no brief, no clean first
    line, a first line carrying anything credential-shaped
    (the screen trips on the whole line, never just the cut),
    or a cut label over the screen's cap."""
    if not brief or not brief.strip():
        return ""
    candidate = _label_candidate(brief)
    if not candidate:
        return ""
    screened = "".join(
        ch for ch in candidate
        if unicodedata.category(ch) not in ("Cf", "Cc"))
    screened = " ".join(screened.split())
    if not screened:
        return ""
    if (_SECRET_VALUE.search(screened) or _LONG_RUN.search(screened)
            or _KEY_PREFIX.search(screened)):
        return ""
    cut = _clause_cut(screened)
    if cut.endswith("."):
        cut = cut[:-1].rstrip()
    if not cut or len(cut) > _LABEL_CAP:
        return ""
    return cut
