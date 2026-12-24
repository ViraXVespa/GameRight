"""The Author's ingress route (GR #1730): her input,
processed in the livestream work's own route, landing as
rows in ``sanitized_texts``.

The design of record (GR #1721) carries a separate route
for the Author's ingress inside the livestream work: her
input processed into safe and condensed output, displayed
only while the livestream is running. Her Question 7
correction states the route and its history: "There was
supposed to be a separate route for my ingress as part of
the livestream thing, and part of that was processing my
input into safe and condensed output to be displayed only
when the livestream is running. The 🤦 thing was supposed
to be as simple as adding a char check in the output
processing and wiring an 'if true' to an event trigger
that gets wired to the signal page." The house built a
separate watcher instead (the facepalm poller, retired
GR #1566); this module is the route as designed, in the
settled SQL design's form (GR #1760). It is not a page
control: the route displays her processed input, and the
standing ruling — livestream control forbidden on the
signal page in every form — is untouched; nothing here
sets the livestream's state, the read below only takes
the viewing state as it is given.

**The processing** is three mechanical acts, in order:

- **The safety screen, in and out.** A closed set of
  credential-shaped pattern classes (below), matched
  mechanically — no model, no judgement — on the raw
  input as it enters and again on the condensed output
  before it is stored, so a credential-shaped string
  never reaches the stored text by either path. A match
  is replaced by a marker naming its class
  (``[screened: credential-assignment]``); the screen
  reports the classes it hit, by name only — a matched
  value is never carried anywhere, not even into the
  processing's own record.
- **The condensation.** Light and deterministic: whole
  sentences kept in order under the route's declared
  word budget (:data:`CONDENSED_WORD_BUDGET`), a single
  over-budget sentence trimmed at a word boundary. The
  Author waived fidelity for this output — "it's fine if
  this is an abstraction. It may be funnier that way. It
  just needs to tell viewers what is happening(ish)." —
  so the condensation is an extract, not a paraphrase,
  and needs no model and no source-consistency: the same
  input condenses to the same output, every time.
- **The ambiguous-case check.** A general check over the
  processed output — not the raw input — for the closed
  named flags of ``domainschema.FIGURE_FLAGS``: each
  flag's marker character standing in the output lands
  the flag on the row. The 🤦 is the set's first member
  (``facepalm``), not the check's purpose: the check is
  the table :data:`AMBIGUOUS_CASES`, one row per flag,
  and a flag with no row in the table is never landed.
  Detection stands here, at processing; the flourish
  effects stand at display, the page's act, wired from
  the row's flags and the read layer's figures accounting
  (``domainread``'s ``standing_figures``, a count over
  the rows carrying a value).

**The write** is the domain layer's own discipline (GR
#1765): one signal, one transaction, the row inserted
into ``sanitized_texts`` — the separate table the Author
directed, carrying the ref of the ledger entry the text
was generated upon in ``source_ref`` — and ``pg_notify``
fired inside the transaction on the domain channel with
a key payload, delivered at commit. A redelivery of the
same ledger entry writes nothing and fires nothing: the
standing row is the record, and reprocessing is not a
route act. The read layer's presentation trigger stands
on ``sanitized_texts`` beside this write, so a landed
row also wakes the prepared state's refresh — the
received-message notice the page's viewers stand under.

**The display read** (:func:`display_texts`) is the
page's read of this route's output: rows from
``sanitized_texts`` only, never the source rows the text
was generated from, and only while the livestream stands
running — off means absent, the rows are not returned at
all. The viewing state is the caller's to state; this
module sets nothing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import domainschema
from .domainwrite import DOMAIN_CHANNEL, domain_payload

#: The condensation's declared budget, in words: the
#: condensed output the route stores and the page
#: displays stands within it. A budget, not a summary's
#: promise — the condensation keeps whole sentences
#: until the next would cross it.
CONDENSED_WORD_BUDGET = 48

#: The screen's marker: a matched span is replaced by
#: this, naming the pattern class that took it. The
#: marker is the only trace a screened span leaves.
SCREEN_MARKER = "[screened: {cls}]"

#: The safety screen's pattern classes, in standing
#: order: (class name, pattern). Mechanical shapes only
#: — the forms a credential or private string takes,
#: never a list of values. A span matching any class is
#: screened whatever else it also is.
SCREEN_CLASSES: tuple[tuple[str, str], ...] = (
    ("private-key-block",
     r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
     r"(?:.*?-----END [A-Z ]*PRIVATE KEY-----)?"),
    ("bearer-token",
     r"Bearer\s+[A-Za-z0-9._~+/=-]{8,}"),
    ("token-shape",
     r"(?:gh[pousr]_[A-Za-z0-9_]{20,}"
     r"|github_pat_[A-Za-z0-9_]{20,}"
     r"|AKIA[0-9A-Z]{16}"
     r"|sk-[A-Za-z0-9]{20,}"
     r"|xox[baprs]-[A-Za-z0-9-]{10,}"
     r"|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})"),
    ("credential-assignment",
     r"(?i)\b(?:api[_-]?key|access[_-]?token|auth[_-]?token"
     r"|client[_-]?secret|password|passwd|secret)\b\s*[:=]\s*\S+"),
    ("basic-auth-url",
     r"[a-zA-Z][a-zA-Z0-9+.-]*://[^\s/:@]+:[^\s/@]+@"),
)

_SCREENERS: tuple[tuple[str, re.Pattern], ...] = tuple(
    (name, re.compile(pattern, re.DOTALL))
    for name, pattern in SCREEN_CLASSES
)

#: The ambiguous-case check's table: (marker, flag), one
#: row per flag the check can land. Every flag named here
#: must stand in ``domainschema.FIGURE_FLAGS`` — the
#: schema's CHECK enforces the set on the row, and the
#: shape tests pin the table against it, so the check
#: can never land a value the row refuses. The 🤦 is the
#: first row, as it is the set's first member.
AMBIGUOUS_CASES: tuple[tuple[str, str], ...] = (
    ("🤦", "facepalm"),
)


def screen(text: str) -> tuple[str, tuple[str, ...]]:
    """One pass of the safety screen over a text: every
    span matching a pattern class replaced by the class's
    marker. Returns the screened text and the classes hit,
    in the classes' standing order — names only, a matched
    value stands in neither."""
    hit: list[str] = []
    out = text
    for name, pattern in _SCREENERS:
        out, count = pattern.subn(
            SCREEN_MARKER.format(cls=name), out)
        if count:
            hit.append(name)
    return out, tuple(hit)


def condense(text: str, *, budget: int = CONDENSED_WORD_BUDGET) -> str:
    """The light condensation: whole sentences in order
    while they stand within the word budget; a first
    sentence that alone crosses the budget trimmed at a
    word boundary, the trim marked. Deterministic — the
    same input condenses to the same output."""
    text = " ".join(text.split())
    if len(text.split()) <= budget:
        return text
    sentences = re.split(r"(?<=[.!?])\s+", text)
    kept: list[str] = []
    words = 0
    for sentence in sentences:
        count = len(sentence.split())
        if kept and words + count > budget:
            break
        if not kept and count > budget:
            trimmed = " ".join(sentence.split()[:budget])
            return f"{trimmed} …"
        kept.append(sentence)
        words += count
    return " ".join(kept)


def ambiguous_flags(text: str) -> tuple[str, ...]:
    """The ambiguous-case check over a processed text: the
    flags whose marker stands in it, in the table's
    order. The check reads the text it is given — the
    route runs it on the processed output, so a marker
    the condensation or the screen removed lands no
    flag."""
    return tuple(
        flag for marker, flag in AMBIGUOUS_CASES if marker in text
    )


@dataclass(frozen=True)
class ProcessedText:
    """One input's processing, whole: the body the route
    stores, the flags the check landed on it, and the
    screen classes hit along the way (names only)."""

    body: str
    flags: tuple[str, ...]
    screened: tuple[str, ...]


def process_text(raw: str) -> ProcessedText:
    """The route's processing, whole: screen in,
    condense, screen out, and the ambiguous-case check
    over what stands. The screen runs on both sides of
    the condensation because the condensation is an
    extract of the screened text and the stored text is
    the screened output — a credential-shaped span
    reaches the store by neither path."""
    screened_in, hit_in = screen(raw)
    condensed = condense(screened_in)
    body, hit_out = screen(condensed)
    screened = tuple(
        name for name, _ in SCREEN_CLASSES
        if name in hit_in or name in hit_out
    )
    return ProcessedText(
        body=body, flags=ambiguous_flags(body), screened=screened)


@dataclass(frozen=True)
class IngressReceipt:
    """One receive act's record: the row it stands on,
    the flags and screen classes its processing landed,
    and the writes performed — empty when a redelivery
    found its row standing and wrote nothing."""

    row_id: int
    source_ref: str
    flags: tuple[str, ...]
    screened: tuple[str, ...]
    writes: tuple[str, ...]


class AuthorIngress:
    """The Author's ingress route over one Postgres
    connection. One receive at a time: each call is one
    input's transaction — its processing, its row, its
    notice fired inside the transaction (delivered at
    commit) — and a failure rolls the whole act back, so
    an input lands whole or not at all. The connection
    is the caller's; this module stands no store of its
    own over it (the write side's form)."""

    def __init__(self, db):
        self.db = db

    def receive(self, source_ref: str, raw_text: str) -> IngressReceipt:
        """One piece of her input through the route: the
        processing run, the processed text stored in
        ``sanitized_texts`` under the ledger entry's ref,
        and the domain channel noticed with the row's key
        — in one transaction. A receive naming a ledger
        entry whose row already stands returns that row's
        receipt and writes nothing: the row is the record
        of that entry's processing, and a redelivery is
        not a second processing."""
        processed = process_text(raw_text)
        try:
            row = self.db.execute(
                "SELECT id, flags FROM sanitized_texts"
                " WHERE source_ref = %s ORDER BY id LIMIT 1",
                (source_ref,),
            ).fetchone()
            if row is not None:
                self.db.commit()
                return IngressReceipt(
                    row_id=row[0], source_ref=source_ref,
                    flags=tuple(row[1]), screened=processed.screened,
                    writes=())
            row_id = self.db.execute(
                "INSERT INTO sanitized_texts (source_ref, body, flags)"
                " VALUES (%s, %s, %s) RETURNING id",
                (source_ref, processed.body, list(processed.flags)),
            ).fetchone()[0]
            self.db.execute(
                "SELECT pg_notify(%s, %s)",
                (DOMAIN_CHANNEL,
                 domain_payload("sanitized_texts", row_id, source_ref)))
            self.db.commit()
        except Exception:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the record
            raise
        return IngressReceipt(
            row_id=row_id, source_ref=source_ref,
            flags=processed.flags, screened=processed.screened,
            writes=("sanitized_text.insert",))


def display_texts(db, *, livestream_running: bool,
                  limit: int = 20) -> list[dict]:
    """The page's read of the route's output: the newest
    stored texts, from ``sanitized_texts`` only — never
    the source rows the texts were generated from — and
    only while the livestream stands running. Off means
    absent: with the mode off the read returns nothing,
    and no placeholder stands in its place. The viewing
    state is stated by the caller; this read sets
    nothing and reads no other table."""
    if not livestream_running:
        return []
    rows = db.execute(
        "SELECT id, source_ref, body, flags, created_at"
        " FROM sanitized_texts ORDER BY id DESC LIMIT %s",
        (limit,),
    ).fetchall()
    return [
        {
            "id": row[0],
            "source_ref": row[1],
            "body": row[2],
            "flags": list(row[3]),
            "created_at": row[4].isoformat() if row[4] else None,
        }
        for row in rows
    ]
