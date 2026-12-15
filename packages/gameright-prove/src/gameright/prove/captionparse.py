"""The rendered-text extraction half of caption-correspondence
(issue #640): what a built artefact presents, read from its
HTML. A *card* is an element carrying the card attribute; its
rendered text is its subtree's text — script and style
subtrees excluded, block boundaries read as word boundaries,
whitespace collapsed — as rendering presents it. The judgement
half (denominations, equality, the verdict) is ``captioncorr``.
"""
from __future__ import annotations

from html.parser import HTMLParser

_NO_TEXT_TAGS = ("script", "style")

# Block-level elements: a block boundary is a word boundary
# in the rendered text (a heading and the paragraph under it
# are two lines, not one joined word); an inline element's
# boundary is not. ``br`` is a break.
_BLOCK_TAGS = frozenset(
    "address article aside blockquote br dd div dl dt fieldset "
    "figcaption figure footer form h1 h2 h3 h4 h5 h6 header hr li "
    "main nav ol p pre section table td th tr ul".split())


def _collapse(text: str) -> str:
    """Whitespace collapsed: the equality's only normalization."""
    return " ".join(text.split())


class _CardParser(HTMLParser):
    """Collect one HTML file's cards, each with its subtree's
    text (a nested card's text counts toward its ancestors')."""

    def __init__(self, card_attr: str):
        super().__init__(convert_charrefs=True)
        self._attr = card_attr
        self.cards: list = []
        self._open: list[tuple[str, list[str] | None]] = []
        self._muted = 0  # script/style depth

    def _card_id(self, attrs) -> str | None:
        for name, value in attrs:
            if name == self._attr:
                return value if value is not None else ""
        return None

    def _boundary(self) -> None:
        if self._muted:
            return
        for _tag, capture in self._open:
            if capture is not None:
                capture.append(" ")

    def handle_starttag(self, tag, attrs):
        if tag in _NO_TEXT_TAGS:
            self._muted += 1
        if tag in _BLOCK_TAGS:
            self._boundary()
        card = self._card_id(attrs)
        capture: list[str] | None = [] if card is not None else None
        self._open.append((tag, capture))
        if card is not None:
            self.cards.append((card, capture))

    def handle_endtag(self, tag):
        if tag in _NO_TEXT_TAGS and self._muted:
            self._muted -= 1
        if tag in _BLOCK_TAGS:
            self._boundary()
        # Pop through the matching open element.
        for i in range(len(self._open) - 1, -1, -1):
            if self._open[i][0] == tag:
                del self._open[i:]
                return

    def handle_data(self, data):
        if self._muted:
            return
        for _tag, capture in self._open:
            if capture is not None:
                capture.append(data)

    def finish(self) -> list[tuple[str, str]]:
        return [(card, _collapse("".join(parts))) for card, parts in self.cards]


