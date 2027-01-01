"""The event envelope (plan §3.6).

Every movement the signaling layer carries is one immutable event in
this envelope. The journal stores events and nothing else: facts that
something happened, with source links and timestamps — never what is
true now. An event carries no issue bodies, no diffs, no tokens, and
no personal data beyond names already on the public records.

Two identities ride on every event, and the distinction is the
dedupe mechanism:

- ``source_key`` names the source record or transition the event was
  derived from (a comment's id, an issue's close at a stated
  ``updated_at``, a queue job's finish). The same source movement
  seen by both intake paths — reported and observed — derives the
  same ``source_key``, so the router fires it once.
- ``source_hash`` is the SHA-256 of the canonical source record the
  adapter read, so a later read can prove the event was derived from
  the record it claims.

``occurred_at`` is the source's clock; ``observed_at`` is ours. Both
ride along so clock skew is visible, never silent (§4.5: elapsed
times are computed from timestamps, never narrated).

An event may also carry a **viewer line** (``line``, the Author's
stated form on #951, 2026-12-17): at most 15 words of plain
language for an outside viewer, written by the worker doing the
work at the moment of movement, as a field on the emission it
already sends. The envelope holds the authored words verbatim and
refuses a line over the limit — the store never trims an author's
words into the limit, because a machine cut wearing the author's
name would falsify the line's provenance. Where no line was
authored, derivation at serve time may extract one from the text
the event itself carries (see ``lines.py``); the authored field
here is the only line the journal ever stores.

An event may likewise carry a worker's **work label**
(``label``): the worker's own words for the work in its hands,
riding its started movement. The board states a worker's
name from the label where one stands — the raw session
identifier an event's ``worker`` field carries is for joins in
the feed, never for a viewer's eye.

An event may likewise carry a worker's **GUIP phase**
(``phase``, issue #1079, the Author's direction of 2026-12-17:
"we should have them signal their GUIP state"): the step of
the house's work loop — Gather, Understand, Implement, Prove —
the worker stands in, stated by the worker itself on its
lifecycle movements (its started states the step it takes the
work up in; its finished, the step the work ended in). The
field is optional and additive: an emission that carries none
is complete as it stands, and nothing anywhere infers a phase
from silence — the board's coarse read of a standing worker
that stated none is a derivation the board states as its
own (design/signal.md), never a value written back into the
journal under the worker's name. A phase outside the four
steps is refused here, in plain words, rather than carried
into the record under a name the loop does not state.

An event may likewise carry a worker's **door** (``door``,
issues #1157, #1229): a door of the carried map
(``design/routes.yaml``) — the door the work's address
resolves to, the deconfliction line it was dispatched along
(the Author's direction on #951, 2026-12-17: the work is
dispatched by door/job so it doesn't collide). A door name
is that door's name as the map declares it, in plain words:
at most ``DOOR_CHAR_LIMIT`` characters, a single line — no
control or format characters — and nothing else is a door.
The field is optional and additive, in the phase field's
form: stated by the dispatcher on the worker's lifecycle
emissions (the dispatch/finish wrapper's ``--door``, on both
acts — the door's name, or the ``door.job`` address the work
was dispatched under), resolved by the wrapper against the
standing tree's map before it rides the record
(``doorresolve``), derived by the script reader at the spawn
join where the worker's brief states one in the same form,
and never inferred — a worker dispatched before the supply
stood, or whose desk named no door, carries none, and the
absence is the record's, stated, not papered over. This
envelope guards the name's form only: it holds no map and
resolves nothing, and carries the resolved door verbatim.
A name outside the grammar is refused here, in plain words,
rather than carried into the record under a name the map
does not hold.

One event type is stated whole here, because its form
is the contract several doors share: the **direction event**
(``principal.directed``, issue #1082, the Author's ask of
2026-12-17: livestream mode — "off by default, her switch
alone; while on, the page carries her direction as events,
never raw chat text"). The deployment's declared principal
— the Author — directs a desk or a worker at a piece of
work, and the desk that received the direction records it
at the act of receiving. The event states who she directed
(a desk, in ``sub_contact``; a worker, in ``worker``, where
the direction was aimed at one), at what (the work's
reference, in ``refs``), and a summary of the direction in
the ``line`` field — under the viewer line's own discipline:
at most ``LINE_WORD_LIMIT`` words of plain language,
**authored by the receiving desk at the act of receiving**,
the way a worker authors its line. The summary is never
raw chat text and never extracted from chat text by a
model: a direction no desk has stated in summary form is
not in the journal at all. The form is enforced here, in
plain words, at every door the envelope guards: a direction
event naming no directed party, carrying no work
reference, or carrying no authored summary is refused
rather than recorded half-stated. Recording is not gated
by the board's livestream switch — the journal is the
house's record, and a direction is recorded when it is
received whether or not any page is watching; the switch
gates only the page's carrying (design/signal.md states the
mode whole).

"""
from __future__ import annotations
from .event import (
    Event,  # noqa: F401
    UnknownSchema,  # noqa: F401
    configure_display_tz,  # noqa: F401
    display_tz,  # noqa: F401
    format_ts,  # noqa: F401
    hash_record,  # noqa: F401
    make_event,  # noqa: F401
)
from .refusals import (
    DIRECTED_TYPE,  # noqa: F401
    DOOR_CHAR_LIMIT,  # noqa: F401
    FLAG_CLEARANCES,  # noqa: F401
    FLAG_CLEARED_TYPE,  # noqa: F401
    FLAG_SPECIES,  # noqa: F401
    FLAG_STOPPED_TYPE,  # noqa: F401
    LINE_WORD_LIMIT,  # noqa: F401
    OWNER_WORD_GIVEN,  # noqa: F401
    PHASES,  # noqa: F401
    PROVENANCES,  # noqa: F401
    SCHEMA_VERSION,  # noqa: F401
    assignment_refusal,  # noqa: F401
    assignment_steps_pattern,  # noqa: F401
    direction_refusal,  # noqa: F401
    door_refusal,  # noqa: F401
    flag_refusal,  # noqa: F401
    line_word_count,  # noqa: F401
)
