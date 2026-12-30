"""The friction pool's scrape, fired per entry
(issue #639): the pool and consumed-set parses.

DepthDriver's desks append friction entries to a
house pool file the moment they hit GameRight
friction, and this desk's scrape converts what
holds up into issues. The scrape ran on a
4-hourly cadence and nothing fired on the append
itself, so every entry waited up to four hours
for conversion — a standing shape, named by the
realtime-gates audit (2026-12-14, class (c)),
not a repeated failure. This module, the read
(``statusfrictionread``) and the act
(``statusfrictionact``) are the machinery the
append trigger and the cadence now share, so
the trigger fires per entry, the cadence
retires to backstop, and the two never convert
the same entry twice:

- **the pending read** — the pool's entries
  against the consumed set, naming every entry
  no scrape has dispositioned. It is both
  paths' read: the append hook fires on it,
  and the cadence run reads it as its worklist,
  so a scrape starting from the pending list
  cannot re-convert what the other path took.
- **the consume act** — a scrape records its
  dispositions in the state file through the
  act, in the file's own form, validated
  before anything is written and idempotent
  over entries already consumed: the dedupe
  law made mechanical.
- **the fired set** — the append hook's own
  state: the headings it has already fired on.
  A pending entry the hook has fired on stands
  pending until a scrape consumes it, and the
  hook must not wake the desk for it on every
  poll; the read names the *fire* set (pending
  and not yet fired) apart from the pending
  set, and the hook's real runs record it,
  its dry runs never do. An entry whose wake
  was lost stands fired-but-unconsumed and is
  not re-fired: the cadence backstop is its
  guarantee, which is what the backstop is
  for. The hook script is carried in the hook
  estate (GR #2903) —
  gameright-core's
  ``data/hook-estate/scripts/gameright-friction-append.sh``,
  installed into ``~/hooks/`` by
  ``gameright setup hook-estate``; it is a
  thin shell over this command, so the
  decision it makes is the decision tested
  here.

The state's own edge stands in the parse: the
state file may carry a ``## Not consumed``
section — entries a scrape read and
deliberately left open. Headings listed there
do not count as consumed; a later run section
recording the same heading does (the live
file carries exactly that supersession). The
pool's addendum lines belong to their entry;
only headings are entries.

The run's states follow the family: ``sound``
(both files read, the pool in its shape),
``defective`` (the pool is not in its shape —
no ``## Entries`` section, or no entry
headings in it: the format drifted, and a
"nothing pending" over a drifted pool would
be a vacuous pass), and ``unverified`` (a
file that had to be read could not be —
named, never an empty pass). A missing state
file is a sound read with an empty consumed
set: the scrape creates the file when it
first consumes, so its absence means nothing
has been consumed yet. A missing pool is
unverified: there is no pool to read. The
run fails on any state but sound.

This command is standalone by design, like
gates-check: the pool and its state are house
files, read fresh at the moment of the scrape
— an event on the trigger path, a cadence on
the backstop — and no packet section could be
anything but a stale copy of them.

MCP classification (see ``gameright.core.mcp``):
``status friction-scrape`` classifies **by its
arguments** — the bare run reads and writes
nothing; the act half's ``--record`` writes
the state file, and ``--record-fired`` writes
the fired set, so those runs write.
"""
from __future__ import annotations

import json
import re

ENTRIES_HEADING = "## Entries"
NOT_CONSUMED = "not consumed"

_SECTION_RE = re.compile(r"^##\s+(.+?)\s*$")
_ENTRY_RE = re.compile(r"^###\s+(.+?)\s*$")
_ITEM_RE = re.compile(r"^-\s+(.+?)\s*$")
_SEP = " — "

PROVENANCE = (
    "the pool and the consumed set read from {pool} and "
    "{state} at {at}; the pending set is the pool's "
    "entries minus the state file's recorded headings, "
    "computed from that one read of each — the trigger "
    "and the cadence read the same ledger, so an entry "
    "either path consumed is invisible to the other"
)


def parse_pool(text: str) -> list[dict]:
    """The pool's entries, in file order. Each
    entry: its ``heading`` (the ``### `` line's
    text, verbatim) and its ``body`` (the lines
    up to the next heading — addenda belong to
    their entry). Entries live under the
    ``## Entries`` section; a later ``## ``
    section ends the region. Returns [] when
    the text carries no entries region — the
    caller names that defective."""
    entries: list[dict] = []
    in_region = False
    current: dict | None = None
    for line in text.splitlines():
        section = _SECTION_RE.match(line)
        if section:
            if line.strip() == ENTRIES_HEADING:
                in_region = True
            elif in_region:
                break
            current = None
            continue
        if not in_region:
            continue
        heading = _ENTRY_RE.match(line)
        if heading:
            current = {"heading": heading.group(1), "body": []}
            entries.append(current)
        elif current is not None:
            current["body"].append(line)
    return entries


def match_heading(text: str, headings) -> str | None:
    """The pool heading a state item or a
    ``--record`` value names: the heading the
    text equals, or carries followed by
    `` — `` and its note. The match runs
    against the pool's own headings because the
    text cannot delimit itself — a heading may
    itself contain `` — `` (a desk's name can:
    "Video B — Backup"), and one heading may
    stand as another's prefix (the same desk,
    the same surface, a trailing qualifier), so
    the longest heading satisfying the rule
    wins. None when no heading matches."""
    best: str | None = None
    for heading in headings:
        if text == heading or text.startswith(heading + _SEP):
            if best is None or len(heading) > len(best):
                best = heading
    return best


def parse_consumed(text: str, headings) -> set[str]:
    """The consumed set: the headings the state
    file's scrape-run sections record, matched
    against the pool's headings (see
    ``match_heading``). Items under the
    ``## Not consumed`` section do NOT count —
    that section lists what a scrape left
    open — and a heading a later run section
    records counts even if an earlier
    not-consumed section named it: the run
    section is the disposition, the other a
    note. An item naming no pool heading is
    not a consumption of anything in this
    pool."""
    consumed: set[str] = set()
    counted = False
    for line in text.splitlines():
        section = _SECTION_RE.match(line)
        if section:
            counted = section.group(1).strip().lower() != NOT_CONSUMED
            continue
        if not counted:
            continue
        item = _ITEM_RE.match(line)
        if item:
            heading = match_heading(item.group(1), headings)
            if heading is not None:
                consumed.add(heading)
    return consumed


def pending_entries(
    entries: list[dict], consumed: set[str]
) -> list[dict]:
    """The pool's entries no scrape has
    dispositioned, in pool order — the one
    pending computation both scrape paths
    read."""
    return [e for e in entries if e["heading"] not in consumed]


def parse_fired(text: str) -> list[str] | None:
    """The append hook's fired set from its JSON
    file (a list of headings), or None when the
    text is not that shape — a present-but-
    foreign fired file is a problem, never a
    silent reset to unfired."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, list) or not all(
        isinstance(h, str) for h in data
    ):
        return None
    return list(data)
