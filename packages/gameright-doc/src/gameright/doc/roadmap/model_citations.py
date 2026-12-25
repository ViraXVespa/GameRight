from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .model import Item
import re


# ---------------------------------------------------------------------------
# prose citations — the "also cites #N" convention (#268)
# ---------------------------------------------------------------------------
#
# DepthDriver's roadmap records an item's further citations as an
# "also cites #N" line in its `want`: model v3's `issue:` field
# named one issue, so the extra citations stand in the prose until
# the field grew the comma list. Derivation must read them — an
# item whose primary issue is closed but whose also-cited issues
# stand open is NOT done, and reading only the field derives done
# silently. The recognised prose form is exactly the recorded
# convention: the words "also cites" (or "also cite" / "also
# citing") followed by issue numbers as #N, joined by commas,
# "and" or "&". Any other issue number in prose — "carries #731",
# "under #728's own design thread", "(#838-#841)" — is a mention,
# not a citation, and is neither collected nor flagged.


ALSO_CITES_RE = re.compile(r"also\s+(?:cites?|citing)\b", re.IGNORECASE)


_CITE_STEP_RE = re.compile(r"\s*(?:,|&|\band\b)?\s*#(\d+)")


_CITE_BROKEN_RE = re.compile(r"\s*(?:,|&|\band\b)?\s*#")


def _consume_cites(rest: str) -> tuple[list[int], bool]:
    """The #N list an "also cites" clause names: numbers joined
    by commas, "and" or "&", consumed from the start of `rest`.
    Returns (numbers, broken) — broken when the clause still
    names a citation the list cannot consume: no numbers at all
    ("also cites the design thread", "also cites 728"), or a '#'
    with no digits after it once the list ends ("also cites #729
    and #abc")."""
    nums: list[int] = []
    pos = 0
    while True:
        m = _CITE_STEP_RE.match(rest, pos)
        if m is None:
            break
        nums.append(int(m.group(1)))
        pos = m.end()
    broken = not nums or _CITE_BROKEN_RE.match(rest, pos) is not None
    return nums, broken


def _prose_citations(text: str) -> tuple[list[int], list[str]]:
    """One prose field's citations: (numbers, garbled snippets) —
    every "also cites" clause's numbers in order, and for each
    clause that names a citation the collector cannot consume,
    the clause's text (squished, bounded) for the problem line
    to quote."""
    nums: list[int] = []
    garbled: list[str] = []
    for m in ALSO_CITES_RE.finditer(text):
        got, broken = _consume_cites(text[m.end():])
        nums.extend(got)
        if broken:
            snippet = " ".join(text[m.start():m.start() + 48].split())
            garbled.append(snippet)
    return nums, garbled


# The item fields prose citations are read from: the narrative an
# adopter writes about the item. (`manual:` is a declaration, not
# narrative, and `needs:` / `group:` are tags — citations are not
# read from them.)
PROSE_FIELDS = ("title", "want")


def prose_citation_problems(it: "Item") -> list[str]:
    """The citation-shaped prose in an item that the collector
    cannot consume. An unconsumed citation means derivation
    would read only part of the item's citation and present it
    as the whole — so `check` names it, in plain words, instead
    of letting the partial read pass silently."""
    out: list[str] = []
    for key in PROSE_FIELDS:
        _nums, garbled = _prose_citations(it.fields.get(key, ""))
        for snippet in garbled:
            out.append(
                f"item {it.id or '(no id)'}: the citation "
                f"{snippet!r} in its `{key}:` names issue(s) in a "
                "shape this tool cannot read — an 'also cites' "
                "clause must list issue numbers as #N (e.g. "
                "'also cites #729 and #730'). Until it parses, "
                "derivation would read only part of the item's "
                "citation; fix the clause, or move the citation "
                "into the `issue:` field"
            )
    return out
