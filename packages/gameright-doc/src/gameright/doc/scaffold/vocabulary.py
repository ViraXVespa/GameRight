from __future__ import annotations
from .names import _paragraphs, _status_key_section, _words


def declared_vocabularies(index_text: str) -> tuple[list[str], list[str]]:
    """(kinds, lifecycles) the index's status key declares.

    Kinds come from the paragraph that opens with the word
    "Kinds"; lifecycles from the paragraph that opens with
    "Lifecycle" or, in the protocol index's phrasing, the one
    that calls the lifecycle set a closed set. An index that
    declares a set nowhere yields an empty list for it — the
    caller refuses rather than inventing a default (issue
    #178's rule: no vacuous pass, no invented default)."""
    section = _status_key_section(index_text)
    kinds: list[str] = []
    lifecycles: list[str] = []
    for para in _paragraphs(section):
        flat = " ".join(para.split())
        if not kinds and flat.startswith("Kinds"):
            kinds = _words(para)
        if not lifecycles and (
            flat.startswith("Lifecycle")
            or ("lifecycle" in flat and "closed set" in flat)
        ):
            lifecycles = _words(para)
    return kinds, lifecycles
