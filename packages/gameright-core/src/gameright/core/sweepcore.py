"""The public-surface sweep's pure core (issue #676).

The classification half of the sweep, with no I/O: given
a pattern corpus and a text, find the hits, classify
each by *shape*, and plan the excision of the one
mechanical shape (the cutting and its verification live
in ``sweepcut``, the committed-file read in
``sweepgrep``, the API door in ``sweep``/``sweepapi``).
It judges nothing about meaning — docs/sweep.md carries
the full account of the hand sweeps this mechanizes.

The corpus is data, one pattern per line, each line
carrying a class tag:

    grant<TAB>a verbatim invocation of the banned class
    record<TAB>a ruling record or provenance recital

The tags are the corpus author's classification of the
*pattern*; the shape classification below is the tool's,
of each *hit*:

- ``block`` — a ``grant`` hit standing alone: its whole
  paragraph (or heading section) is the banned material
  and nothing else, bar markdown dressing. The one
  mechanically excisable shape.
- ``woven`` — a ``grant`` hit woven into other text:
  a sentence-level judgement, so it queues, unedited.
- ``record`` — a ``record`` hit, whatever its shape:
  queued too, default keep — the record of a decision
  is not an invocation of one, and the calls on the
  queue are the sweep's value, not its toil.

Matching is literal and case-sensitive: the corpus
carries its variants explicitly, as the hand sweeps'
verbatim corpus did — a normalized matcher would widen
what the corpus author wrote, silently.

A corpus may also carry a *class line* —
``class<TAB>name`` — enabling one of the shipped
pattern classes (issue #999). The enabling is an
authored act recorded where the corpus is recorded,
exactly as a corpus entry is; a class is off unless a
corpus names it. Each class carries its own matcher in
its own module, fenced from this one: no corpus entry
enters a class's shapes, and no class shape enters the
corpus. This module knows the classes' names only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import sweepcred
from .sweepcut import excised_lines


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


def classify_item(text: str, patterns: list[Pattern]) -> ItemPlan:
    """Classify one text's hits into blocks and plan the
    excision of the block-shaped ones. Queue-shaped hits
    never enter the new text's making: the planned text
    differs from the original only inside excised ranges."""
    lines = text.split("\n")
    starts = _line_starts(lines)
    hits = find_hits(text, patterns)
    blocks: list[Block] = []
    claimed: set[int] = set()  # line indexes already inside a block

    def hits_in(first: int, last: int) -> list[Hit]:
        lo, hi = starts[first], starts[last] + len(lines[last])
        return [h for h in hits if lo <= h.start and h.end <= hi]

    def judge(first: int, end: int) -> Block:
        """Judge the unit lines[first:end] by the hits it
        holds: a record hit queues the unit as a record;
        grant hits whose removal leaves only dressing
        make it a block; anything else is woven. A unit
        opening with a heading line is also a block when
        everything under the heading is block-shaped on
        its own — the heading is the banned block's own
        title, part of the block it titles."""
        inside = hits_in(first, end - 1)
        names = sorted({h.pattern.text for h in inside})
        if any(h.pattern.tag == "record" for h in inside):
            return Block(first, end, "record", names)
        block_text = "\n".join(lines[first:end])
        base = starts[first]
        spans = [(h.start - base, h.end - base) for h in inside if h.pattern.tag == "grant"]
        if spans and _residue_is_dressing(block_text, spans):
            return Block(first, end, "block", names)
        if _HEADING_RE.match(lines[first]) and first + 1 < end:
            body = judge(first + 1, end)
            if body.shape == "block":
                return Block(first, end, "block", names)
        return Block(first, end, "woven", names)

    # Heading hits first: a banned heading's unit is its
    # whole section, judged as one block.
    for hit in hits:
        line = _line_of(starts, hit.start)
        if line in claimed or not _HEADING_RE.match(lines[line]):
            continue
        first, end = _section_range(lines, line)
        block = judge(first, end)
        blocks.append(block)
        claimed.update(range(first, end))
    # Every remaining hit is judged over its paragraph.
    for hit in hits:
        line = _line_of(starts, hit.start)
        if line in claimed:
            continue
        last = _line_of(starts, max(hit.start, hit.end - 1))
        first, end = _paragraph_range(lines, line, last)
        block = judge(first, end)
        blocks.append(block)
        claimed.update(range(first, end))

    # A block-shaped paragraph that is a heading's whole
    # section — nothing between it and the heading but
    # blanks, nothing after it in the section but blanks
    # — takes the heading with it: the heading is that
    # block's title, and leaving it would strand a title
    # over nothing (the `## Authorization` sections).
    for block in blocks:
        if block.shape != "block":
            continue
        above = block.start_line - 1
        while above >= 0 and not lines[above].strip():
            above -= 1
        if above < 0 or not _HEADING_RE.match(lines[above]):
            continue
        _, section_end = _section_range(lines, above)
        if all(
            not lines[i].strip() or block.start_line <= i < block.end_line
            for i in range(above + 1, section_end)
        ):
            block.start_line = above

    blocks.sort(key=lambda b: b.start_line)
    removed = [(b.start_line, b.end_line) for b in blocks if b.shape == "block"]
    new_text = "\n".join(excised_lines(lines, removed)) if removed else text
    return ItemPlan(blocks=blocks, new_text=new_text, removed=removed)
