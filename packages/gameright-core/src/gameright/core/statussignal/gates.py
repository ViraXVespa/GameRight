from __future__ import annotations
import re


# The signal kinds the registry's own header names:
# the go-signals main sends for gated work. The
# vocabulary is closed, like every vocabulary in this
# family — a kind outside it is refused in plain words
# rather than improvised around.
KINDS = ("settled-build", "release", "shoot", "send", "publish")


_WORDING = {
    "settled-build": "the build stands settled; proceed",
    "release": "released to proceed",
    "shoot": "cleared to shoot",
    "send": "cleared to send",
    "publish": "cleared to publish",
}


_WS_RE = re.compile(r"\s+")


def _norm(text: str) -> str:
    return _WS_RE.sub(" ", text or "").strip().lower()


def match_gates(entries: list[dict], work: str) -> list[dict]:
    """The gates the named work resolves against: the
    work string, normalized, found in the gate's title
    or its held work, likewise normalized. Substring
    over the entry's own words — the registry is small,
    hand-kept, and read by the person it gates, so the
    match rule is the one a reader can predict from
    the entry in front of them."""
    needle = _norm(work)
    if not needle:
        return []
    return [
        entry
        for entry in entries
        if needle in _norm(entry["title"])
        or needle in _norm(entry["held_work"] or "")
    ]


def _gate_line(entry: dict) -> str:
    """One matched gate's line on a printed signal:
    its state, and the record the signal stands on —
    the State line for a release, the Override field
    for the Author's recorded word."""
    name = f"Gate {entry['id']} · {entry['title']}"
    if entry["state_word"] == "RELEASED":
        # The State line's own text opens with the word
        # and carries the citation the signal stands on.
        return f"{name} — {entry['state']}"
    return (
        f"{name} — {entry['state_word']}, released for "
        "this signal by the Author's word recorded on "
        f"the entry: {entry['override']}"
    )


def _release_text(entry: dict) -> str:
    """What releases a blocking gate, in its own words:
    its Releases on field where it carries one, else
    its Gate field."""
    return entry["releases_on"] or entry["gate"] or ""
