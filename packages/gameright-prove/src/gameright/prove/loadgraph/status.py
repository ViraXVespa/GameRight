from __future__ import annotations
import re
from pathlib import Path


# The doc paths a routes file can name: the design docs it routes,
# a tree's docs/ folder, and — since the two-folder split (issue
# #95) — protocol/ docs. Routes name protocol docs in their boot,
# requires, gates and indexes sections (the starter's skeleton in
# issue #139 does exactly that), and a named file is existence-
# checked whatever folder it lives in. Protocol docs are NOT
# required to be routed: the protocol index is their front door
# (docs/doc.md), so the "doc not routed" failure below stays a
# design-only rule.
_ROUTE_REF_RE = re.compile(r"(?<![\w.-])(?:[\w.-]+/)?(?:design|docs|protocol)/[\w./-]+\.md")


_HEADING_RE = re.compile(r"^#{1,6}\s")


_BACKTICK_RE = re.compile(r"`([^`]+)`")


_PARENS_RE = re.compile(r"\([^()]*\)")


def _status_key_span(text: str) -> tuple[int, int] | None:
    """(start, end) line indexes of an index's ## Status key
    section — the heading line at start, running to the next
    heading of the same or higher level — or None when the index
    carries no status key. The one locator both status-key
    readers share (issue #322): a heading is read with its
    leading whitespace stripped, and the first heading whose text
    names the status key, in any case, opens the section, so the
    vocabulary check above and the truthfulness check below can
    never read different sections of the same index."""
    lines = text.splitlines()
    start = None
    level = 0
    for i, line in enumerate(lines):
        stripped = line.strip()
        match = _HEADING_RE.match(stripped)
        if match and "status key" in line.lower():
            start = i
            level = len(stripped) - len(stripped.lstrip("#"))
            break
    if start is None:
        return None
    end = len(lines)
    for i in range(start + 1, len(lines)):
        stripped = lines[i].strip()
        match = _HEADING_RE.match(stripped)
        if match and len(stripped) - len(stripped.lstrip("#")) <= level:
            end = i
            break
    return start, end


def _status_key_paragraphs(text: str) -> list[str]:
    """The paragraphs of an index's ## Status key section, wrapped
    lines joined; [] when the index carries no status key. A
    heading of any level ends the paragraph run: a heading line
    is never paragraph content."""
    span = _status_key_span(text)
    if span is None:
        return []
    start, end = span
    lines = text.splitlines()
    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines[start + 1 : end]:
        if _HEADING_RE.match(line.strip()):
            break
        if line.strip():
            current.append(line.strip())
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return paragraphs


def _declared_words(paragraph: str) -> list[str]:
    """The backticked words a status-key paragraph declares, its
    parenthesised glosses removed first (a gloss may itself quote
    a word — the `Status:` in the Kinds lead-in is not a kind).
    The words are the list the paragraph declares: spans joined
    by list punctuation alone. The first span whose lead-in is
    prose ends the list — the protocol key's closing sentence
    names `design/README.md` as the other declaring index, and
    that cross-reference is not a fourth lifecycle word."""
    text = _PARENS_RE.sub(" ", paragraph)
    words: list[str] = []
    end = 0
    for match in _BACKTICK_RE.finditer(text):
        if words:
            separator = text[end:match.start()].strip(" ,;:")
            separator = re.sub(r"^(and|or)\b", "", separator).strip(" ,;:")
            if separator:
                break
        word = match.group(1).strip()
        if word and word not in words:
            words.append(word)
        end = match.end()
    return words


def _index_vocabulary(index_path: Path) -> tuple[list[str], list[str]]:
    """(kinds, lifecycle) declared by one folder index's status
    key; either list is empty when the index declares nothing for
    that axis. The protocol key names its lifecycle in the
    paragraph about the docs' Status lines rather than under a
    Lifecycle lead word, so that paragraph is its declaration."""
    if not index_path.is_file():
        return [], []
    text = index_path.read_text(encoding="utf-8-sig", errors="replace")
    kinds: list[str] = []
    lifecycle: list[str] = []
    for paragraph in _status_key_paragraphs(text):
        lead = paragraph.lstrip("*_ ").casefold()
        if lead.startswith("kinds"):
            kinds = _declared_words(paragraph) or kinds
        elif lead.startswith("lifecycle") or (
            "status line" in lead and "lifecycle" in lead
        ):
            lifecycle = _declared_words(paragraph) or lifecycle
    return kinds, lifecycle


def _status_header(text: str) -> str | None:
    """A doc's Status: header value, read the way the starter
    reads it: the first Status: line in the head of the doc,
    before the first section heading. The value is the word(s)
    before the " — " the protocol shape hangs its decided-by
    tail on, with any emphasis wrapping removed; None when the
    doc carries no Status line."""
    for line in text.splitlines()[:15]:
        if line.startswith("Status:"):
            value = line.split(":", 1)[1].split(" — ")[0]
            return value.strip().strip("*_`").strip()
        if line.startswith("## "):
            break
    return None


_HEADING_RE = re.compile(r"^(#{1,6})\s")


_BACKTICK_RE = re.compile(r"`([^`]+)`")
