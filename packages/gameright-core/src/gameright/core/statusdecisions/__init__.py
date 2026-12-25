"""The decisions register, checked against the
record, and the continuity lag stamps (incorporation
slice 5, issue #534; the programme is #526, design
§2.4 and §4).

The open-decisions register is where main gathers
what awaits the Author's ruling and what she has
decided. Its failure mode is on the house's record
(2026-12-11): five of thirteen cards in a decision
deck were already decided, because the deck was
built from titles. Two ops guard the surface, and
both are advisory-output by design (design §7): they
name; main and the Author judge.

``status decisions-check`` verifies the register
(``open-decisions.md`` in the coordination project):

- **every Decided entry carries its citation** —
  a date (its own, or its section heading's), and
  the ruling's verbatim or a pointer that resolves:
  a GitHub issue, pull or comment URL, a ``file:``
  citation into the watching tree, or a comment id
  whose repo the entry names. An entry with neither
  half is an **uncited-decision** defect; a pointer
  in no resolvable form is an
  **unresolvable-citation** defect. A Decided entry
  carrying a date and an attributed verbatim quote
  is **cited-in-register** — the register is the
  record of chat rulings — and the verdict line says
  so rather than dressing it as a fetched source. A
  pointer that cannot be read in the run leaves its
  entry **unverified** when nothing else carries the
  citation: a claimed ruling that does not resolve
  is never passed over, and never upgraded.
- **every Open entry is checked against the
  record** — an entry whose subject already stands
  in a Decided entry is an **already-decided**
  defect (the re-ask, caught on the register before
  any deck is built from it); an entry whose cited
  issue stands closed is a **stale-decided** defect.
  Thread activity after an entry that no resolvable
  ruling explains is a **note**, not a defect: a
  ruling standing only on a thread, nowhere on the
  register, is not mechanically distinguishable
  from discussion, and the check names that limit
  instead of inventing a ruling detector.
- **the deck-preparation use** — ``--issue
  owner/repo#N`` (repeatable) answers for one
  proposed card whether a ruling already stands:
  **already-decided** (the register's entry or the
  thread's closure, the citation named),
  **registered-open** (the card is not new; it
  stands on the register as open),
  **undecided** (no ruling this run could resolve
  stands on the register or the thread), or
  **unverified** (the register claims a ruling for
  it whose citation does not resolve — the card is
  neither passed as open nor taken as decided).

The register's grammar is the family's: ``## Open``
and ``## Decided…`` sections; an entry is a bullet,
a numbered line, or a line opening ``DECIDED``,
with its continuation lines. A subject is a GitHub
issue or pull URL, an ``owner/repo#N`` reference, or
a bare ``#N``. A bare ``#N`` — or a desk-word
reference like ``DD #N`` — names a subject but is no
citation this check can resolve: three boards share
the number space, and the check names the ambiguity
rather than guessing a repo for it.

The register path resolves in order: ``--register
PATH`` → the ``decisions:`` path setting in
design/status.yaml (layered top-level / profile
exactly like ``gates:``) → ``open-decisions.md`` at
the watching tree's root. With ``--register`` given
the config is not loaded at all — an unrelated
config problem must not block the read, the
gates-check rule. ``file:`` citations resolve
against the tree that holds the register.

``status lag-check`` reads the lag stamps of design
§4. A hand-kept surface (the memory and continuity
class slice 0's code map labels) carries one
machine-readable stamp line:

    <!-- lag-stamp: reconciled <ISO instant> \
against <source>; bound <N><m|h|d> -->

The stamp names when the surface was last
reconciled, against what source, and the freshness
bound the surface declares for itself. The check
reads each surface the caller names (``--surface
PATH``, repeatable — the stamp duty itself is
declared per surface in the coordination project's
code map) and reports its stamp's age against its
own declared bound: **fresh**, or the defects
**stale** (past the bound), **unstamped** (no stamp
line stands), **malformed-stamp** (a stamp line
that does not parse, two stamp lines, or an instant
in the future). A surface that cannot be read is
**unverified**, never fresh. No surface named is a
plain-words refusal: a lag check over nothing would
be a vacuous pass in the family's founding shape.

Both sections' states follow the family: ``sound``
when nothing stands against them, ``defective``
when a defect does, ``unverified`` when a read the
verdict needs could not be made — and the runs fail
on any state but sound (the card run: on any card
but undecided / registered-open), so a cadence or a
deck preparation can gate on the exit. The framing
prose of the register stays hand-kept and labelled,
exactly as the design leaves it: the check gates
the facts a deck stands on, never its judgement.

MCP classification (see ``gameright.core.mcp.ACCESS``):
both ops are **read** — they read the register, the
cited sources and the named surfaces, and write
nothing.
"""
from __future__ import annotations
from .cards import (
    compute_card,  # noqa: F401
    run_cards,  # noqa: F401
)
from .handler import decisions_check  # noqa: F401
from .lag import (
    LAG_PROVENANCE,  # noqa: F401
    compute_lag,  # noqa: F401
    lag_check,  # noqa: F401
    lag_lines,  # noqa: F401
    parse_stamp,  # noqa: F401
    run_lag_check,  # noqa: F401
)
from .patterns import REGISTER_REL  # noqa: F401
from .register import (
    decided_subjects,  # noqa: F401
    parse_quotes,  # noqa: F401
    parse_register,  # noqa: F401
    parse_subjects,  # noqa: F401
)
from .resolve import (
    resolve_decided,  # noqa: F401
    resolve_open,  # noqa: F401
)
from .section import (
    CARD_PROVENANCE,  # noqa: F401
    CHECK_PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    run_decisions_check,  # noqa: F401
    section_lines,  # noqa: F401
    unverified_section,  # noqa: F401
)
