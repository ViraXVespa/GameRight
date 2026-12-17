"""Viewer lines: derivation and extraction (issue #951).

The Author's denomination (2026-12-17): every item on the board
may carry a **viewer line** — at most 15 words of plain language
for an outside viewer, something people can watch. The line has
exactly two sources, and the item carries which one on its face:

- **authored** — the worker doing the work wrote the line at the
  moment of movement, as a field on the emission it already sent
  (the envelope's ``line``). Derivation stores those words
  verbatim; nothing rewrites them.
- **extracted** — where no line was authored, derivation takes
  the words the source itself leads with: its markdown heading,
  else its bold lead, else its first sentence, cut at a clause
  boundary to fit the limit. Every word is the source's, in the
  source's order — extraction cannot invent, and a fallback line
  is never dressed up as an authored one.

**No model anywhere in this path** — the rule is the measured
one (the 2026-12-17 extractive test over 300 real comments
across the three repos: 284 fit clean under this rule; the
remaining 16 needed a hard word cap, and under this denomination
they carry **no line** rather than a broken one — a source whose
first clause alone runs over the limit, or that offers no clause
boundary inside it, yields nothing).

Derivation is a pure function of the event, applied where the
journal is served (the publish endpoint's read routes), so the
stored journal is never rewritten and every reader sees the same
line and the same provenance on the item.

The extraction source is denominated narrowly (the correction
recorded on #951 after the first build's live feed measured the
wider reading): a summary is not itself a source text — most
summaries are the adapters' manufactured labels *for* a source,
and passing a label through as a line dresses machine text as
narration. A summary denominates a source text only where the
source's own words ride in it, in ``source_text``'s shapes: a
markdown heading it carries, a bold lead it opens with, or a
human-written title in the adapters' denominated tail forms.
Everything else — comment-by labels, claim records, CI rollups,
tenant sentences, lifecycle labels, relayed tool descriptions —
denominates no source text, and the item carries no extracted
line. Reader-derived workers send no emissions and author no
lines: their items take a line only from a denominated source
on the item (its opening title, in practice) or from an
authored line — a relayed tool description never becomes one.
"""

from __future__ import annotations

import re

from .envelope import LINE_WORD_LIMIT, Event, line_word_count

LINE_SOURCES = ("authored", "extracted")

_HEADING = re.compile(r"^#{1,6}\s+(.*\S)\s*$")
_BOLD_LEAD = re.compile(r"^\*\*(.+?)\*\*", re.DOTALL)
_SENTENCE_END = re.compile(r"[.!?](?=\s|$)")
_DATE_PARENTHETICAL = re.compile(r"\s*\([^()]*\b\d{4}\b[^()]*\)\s*$")

#: The clause boundaries a cut may land on (the measured rule):
#: an em dash, a semicolon, a colon, a comma. The boundary mark
#: itself is not carried into the line.
CLAUSE_BOUNDARIES = ("—", ";", ":", ",")

#: The shortest cut that stands as a line. A boundary that
#: leaves fewer words than this leaves a fragment, not a phrase
#: ("Running" off a long "Running: ..." summary) — the source
#: yields no line instead of a broken stub.
MIN_CUT_WORDS = 3


def _candidate(text: str) -> str:
    """The source's own lead, in the denomination's order: the
    first markdown heading it carries, else the bold lead it
    opens with, else its first sentence."""
    for raw in text.splitlines():
        heading = _HEADING.match(raw.strip())
        if heading:
            return heading.group(1).strip()
    stripped = text.strip()
    bold = _BOLD_LEAD.match(stripped)
    if bold:
        return bold.group(1).strip()
    flat = " ".join(stripped.split())
    end = _SENTENCE_END.search(flat)
    if end:
        return flat[: end.start()].strip()
    return flat


def _drop_date_parenthetical(candidate: str) -> str:
    """A trailing parenthetical carrying a four-digit year is the
    record's date stamp, not the lead's words; it is dropped
    before the fit is measured."""
    return _DATE_PARENTHETICAL.sub("", candidate).strip()


def _fit(candidate: str) -> str | None:
    """The candidate at the limit, or None where it cannot fit
    clean: as written when it already fits; else the longest
    prefix ending at a clause boundary that fits; else nothing —
    never a hard word cap."""
    if line_word_count(candidate) <= LINE_WORD_LIMIT:
        return candidate
    best: str | None = None
    for index, char in enumerate(candidate):
        if char not in CLAUSE_BOUNDARIES:
            continue
        prefix = candidate[:index].rstrip()
        if not prefix:
            continue
        words = line_word_count(prefix)
        if words > LINE_WORD_LIMIT:
            break  # prefixes only grow from here; none later fits
        if words >= MIN_CUT_WORDS:
            best = prefix
    return best


def extract_line(text: str) -> str | None:
    """A viewer line extracted from a source text, or None where
    the source denominates none: no text, no lead, or no clean
    cut inside the limit."""
    if not text or not text.strip():
        return None
    candidate = _drop_date_parenthetical(_candidate(text))
    if not candidate:
        return None
    fitted = _fit(candidate)
    if fitted is None:
        return None
    fitted = fitted.strip()
    if fitted.endswith("."):
        fitted = fitted[:-1].rstrip()
    return fitted or None


#: The adapters' title-carrying colon forms: a head naming the
#: GPU-job label, or a repo#number plus a verb segment, then the
#: human-written title. A colon hard against the number
#: ("<repo>#<n>: comment by …") is the label family and matches
#: nothing here — the head must carry its verb.
_TITLE_TAIL = re.compile(r"^(?:GPU job \w+|[^ ]+#\d+ [^:]+): (.+)$")
_HEAD_FORM = re.compile(r"^(?:Issue|PR) #\d+ ")


def source_text(summary: str) -> str | None:
    """The source text a summary denominates, or None. The
    shapes, in order: the summary itself, when it carries a
    markdown heading or opens with a bold lead (the source's
    own lead rides in it whole); the em-dash tail of the
    headed form ("Issue #952 claimed — <the work>" — the same
    form the page's title rule denominates); the colon tail of
    a title-carrying head ("GPU job finished: <title>",
    "<repo>#<n> PR merged: <title>"). Any other summary is a
    manufactured label and denominates nothing."""
    if not summary or not summary.strip():
        return None
    stripped = summary.strip()
    for raw in stripped.splitlines():
        if _HEADING.match(raw.strip()):
            return summary
    if _BOLD_LEAD.match(stripped):
        return summary
    if _HEAD_FORM.match(stripped) and " — " in stripped:
        return stripped.split(" — ", 1)[1]
    tail = _TITLE_TAIL.match(stripped)
    if tail:
        return tail.group(1)
    return None


def derive_line(event: Event) -> tuple[str, str] | None:
    """The item's viewer line and its provenance, or None where
    the event denominates no line. An authored line stands
    verbatim and its provenance never upgrades or downgrades:
    where one exists, extraction is not consulted. Extraction
    runs only on the source text the event's summary
    denominates — never on the summary as a whole."""
    if event.line and event.line.strip():
        return event.line, "authored"
    text = source_text(event.summary or "")
    if text is None:
        return None
    extracted = extract_line(text)
    if extracted is not None:
        return extracted, "extracted"
    return None


def served_fields(event: Event) -> dict:
    """The fields a served item carries for its viewer line:
    ``line`` and ``line_source``, standing only when a line
    exists — an item with no line carries neither field, so
    absence is the honest shape and never a blank dressed as one."""
    derived = derive_line(event)
    if derived is None:
        return {}
    line, source = derived
    return {"line": line, "line_source": source}
