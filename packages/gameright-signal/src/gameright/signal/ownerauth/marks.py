"""The note's addressing (GR #2338, the note leg's
question 2): free text with marks.

The note itself carries its home, in marks a
deterministic derivation reads at the write — no
agent pass, no reading of the owner's mind:

- ``repo: Owner/Name`` (or a bare ``Name``, homed
  under the owner's account) names the note's repo;
- ``card: #NNNN`` (or ``card: NNNN``) names the card
  in that repo the note belongs on.

A note with a card mark homes to that card, as its
comment. A note with no card mark homes to its
repo's design inbox. A note with no repo mark homes
to the default repo's inbox. The marks are read
wherever they stand in the note's text; the first
mark of each kind governs.
"""
from __future__ import annotations

import re

_REPO = re.compile(r"(?im)^\s*repo:\s*(\S+)\s*$")
_CARD = re.compile(r"(?im)^\s*card:\s*#?(\d+)\s*$")


def derive_home(text: str, *, owner: str, default_repo: str) -> dict:
    """The note's home, derived from its own marks:
    ``{"repo", "issue", "kind"}`` — a card home names
    its issue; an inbox home names none."""
    repo = default_repo
    match = _REPO.search(text or "")
    if match:
        named = match.group(1)
        repo = named if "/" in named else f"{owner}/{named}"
    card = _CARD.search(text or "")
    if card:
        return {"repo": repo, "issue": int(card.group(1)), "kind": "card"}
    return {"repo": repo, "issue": None, "kind": "inbox"}
