from __future__ import annotations
import re
from dataclasses import dataclass, field
from .. import sweepcred


TAGS = ("grant", "record")


#: The tag of a corpus line that enables a shipped
#: pattern class instead of naming a pattern.
CLASS_TAG = "class"


#: The shipped pattern classes a corpus may enable by
#: name. Each class's matcher lives in its own module;
#: the grammar knows the names, nothing more.
CLASSES = (sweepcred.CLASS_NAME,)


#: What may surround a banned span inside a standalone
#: block without making the block say anything else:
#: whitespace and markdown dressing (heading and quote
#: markers, list bullets, emphasis, code ticks, brackets,
#: the full stop a standalone sentence ends with).
_DRESSING = set(" \t\r\n#>*_-+`~.()[]:;|")


_HEADING_RE = re.compile(r"^(#{1,6})\s")


@dataclass(frozen=True)
class Pattern:
    tag: str
    text: str


@dataclass
class Hit:
    """One pattern occurrence in one text."""

    pattern: Pattern
    start: int  # character offsets into the text
    end: int


@dataclass
class Block:
    """One classified unit of an item's text: the line
    range a hit's shape is judged over."""

    start_line: int
    end_line: int  # exclusive
    shape: str  # "block" | "woven" | "record"
    patterns: list[str] = field(default_factory=list)  # the pattern texts hit


@dataclass
class ItemPlan:
    """The classification of one text: its blocks, and
    the excision the mechanical blocks plan."""

    blocks: list[Block]
    new_text: str  # the text with the block-shape ranges excised
    removed: list[tuple[int, int]]  # line ranges the excision removed

    @property
    def excisable(self) -> list[Block]:
        return [b for b in self.blocks if b.shape == "block"]

    @property
    def queued(self) -> list[Block]:
        return [b for b in self.blocks if b.shape != "block"]


def parse_corpus(text: str) -> tuple[list[Pattern], list[str], str]:
    """(patterns, classes, problem) for a corpus file's
    text. A pattern line is ``TAG<TAB>pattern``; a class
    line is ``class<TAB>name``, enabling the shipped
    pattern class it names (issue #999); blank lines and
    ``#`` lines are neither. A line in no known shape —
    or a class line naming no shipped class — is a
    plain-words problem and the caller refuses: a mistyped
    class name must refuse loudly, never stand as a
    silent non-enablement."""
    patterns: list[Pattern] = []
    classes: list[str] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        tag, sep, rest = raw.partition("\t")
        if tag == CLASS_TAG:
            if not sep or rest not in CLASSES:
                return [], [], (
                    f"line {lineno} of the pattern corpus enables a class "
                    f"the sweep does not ship: {raw!r} (the shipped classes: "
                    f"{', '.join(CLASSES)}). Nothing was swept."
                )
            if rest not in classes:
                classes.append(rest)
            continue
        if not sep or tag not in TAGS or not rest:
            return [], [], (
                f"line {lineno} of the pattern corpus is not "
                f"'TAG<TAB>pattern' with a tag in {TAGS}: {raw!r}. "
                "Nothing was swept."
            )
        patterns.append(Pattern(tag=tag, text=rest))
    if not patterns:
        return [], [], "the pattern corpus names no patterns. Nothing was swept."
    return patterns, classes, ""


def parse_patterns(text: str) -> tuple[list[Pattern], str]:
    """(patterns, problem) for a corpus file's text —
    the corpus grammar's pattern half (``parse_corpus``
    carries the whole of it)."""
    patterns, _classes, problem = parse_corpus(text)
    return patterns, problem


def find_hits(text: str, patterns: list[Pattern]) -> list[Hit]:
    """Every literal occurrence of every pattern, in
    text order, overlapping occurrences included."""
    hits: list[Hit] = []
    for pattern in patterns:
        start = text.find(pattern.text)
        while start != -1:
            hits.append(Hit(pattern=pattern, start=start, end=start + len(pattern.text)))
            start = text.find(pattern.text, start + 1)
    hits.sort(key=lambda h: (h.start, h.end))
    return hits


def _line_starts(lines: list[str]) -> list[int]:
    starts, at = [], 0
    for line in lines:
        starts.append(at)
        at += len(line) + 1
    return starts


def _line_of(starts: list[int], offset: int) -> int:
    line = 0
    for i, start in enumerate(starts):
        if start > offset:
            break
        line = i
    return line


def _paragraph_range(lines: list[str], first: int, last: int) -> tuple[int, int]:
    """The blank-line-delimited block holding lines
    first..last, expanded over non-blank lines."""
    start = first
    while start > 0 and lines[start - 1].strip():
        start -= 1
    end = last + 1
    while end < len(lines) and lines[end].strip():
        end += 1
    return start, end


def _section_range(lines: list[str], heading: int) -> tuple[int, int]:
    """The section a heading line opens: it and its body,
    up to the next heading of the same or higher level."""
    level = len(_HEADING_RE.match(lines[heading]).group(1))
    end = heading + 1
    while end < len(lines):
        match = _HEADING_RE.match(lines[end])
        if match and len(match.group(1)) <= level:
            break
        end += 1
    return heading, end


def _residue_is_dressing(text: str, spans: list[tuple[int, int]]) -> bool:
    """True when the text outside the spans is only
    whitespace and markdown dressing — the block says
    nothing but the banned material."""
    kept, at = [], 0
    for start, end in sorted(spans):
        kept.append(text[at:start])
        at = end
    kept.append(text[at:])
    return all(ch in _DRESSING for ch in "".join(kept))
