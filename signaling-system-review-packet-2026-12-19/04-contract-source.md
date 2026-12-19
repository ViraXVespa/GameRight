---
id: contract-source
date: 2026-12-19
kind: contract-source
sources:
  - GameRight repo: packages/gameright-signal/src/gameright/signal/{envelope,emit,definitions,journal,journal_jsonl,journal_postgres}.py
  - at origin/main when this packet was assembled
---

# Contract source — the signal package's core modules

The modules that carry the contract: the envelope and its event
kinds, the emit form, the command definitions (the emit grammar's
surface), and the journal with its three stores. Each module stands
whole under its repo path, in Python fenced blocks. The packet copy
carries the standing scrubs listed in index.yaml (the endpoint-port
numeral in two help strings is held; the code's semantics are
unchanged — the repo's own source stands unredacted two directories
away, and the held list in index.yaml says why the numeral is not
republished here).


## packages/gameright-signal/src/gameright/signal/envelope.py

```python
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
own (docs/signal.md), never a value written back into the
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

One event type is named whole here, because its form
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
gates only the page's carrying (docs/signal.md states the
mode's whole naming).
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo

SCHEMA_VERSION = 1

PROVENANCES = ("reported", "observed", "derived")

#: The GUIP steps a worker's phase may name (issue #1079), in
#: the loop's own order: the order the board's distance bands
#: read (Gather nearest its desk, Prove farthest).
PHASES = ("gather", "understand", "implement", "prove")

#: The viewer line's limit, in words (the Author's stated form
#: on #951): a line is narration for an audience, short enough to
#: read at a glance on the board's face.
LINE_WORD_LIMIT = 15


def line_word_count(text: str) -> int:
    """A line's length in words: whitespace-separated tokens."""
    return len(text.split())


#: A door name's limit, in characters (issue #1157): the cap
#: the label derivation's screen family carries — a door's
#: name is a name, short enough to stand on the board's face.
DOOR_CHAR_LIMIT = 120


def door_refusal(door: str) -> str:
    """Why this door stands outside the grammar, in plain
    words, or "" where it stands inside it (issues #1157,
    #1229): a door name is a door of the carried map, stated
    in plain words — at most DOOR_CHAR_LIMIT characters, a
    single line, no control or format characters. This
    grammar guards the name's form only; whether the name
    resolves is the map's question, answered at the wrapper
    (``doorresolve``). The envelope raises this refusal and
    the wrappers name it, so the grammar stands in one place."""
    if len(door) > DOOR_CHAR_LIMIT:
        return (
            f"a worker's door is at most {DOOR_CHAR_LIMIT} characters: "
            f"this one carries {len(door)} — the door is a door of the "
            "carried map, stated in plain words, and a name over "
            "the cap is refused, never trimmed"
        )
    if any(unicodedata.category(ch) in ("Cf", "Cc") for ch in door):
        return (
            "a worker's door is a single line of plain words: this one "
            "carries characters that are not — state the door's name "
            "in plain words, or state none"
        )
    return ""

#: The direction event's type (issue #1082): the deployment's
#: declared principal directing a desk or a worker at a piece
#: of work, recorded by the desk that received the direction.
#: The principal's other first-class type is the GitHub
#: adapter's ``principal.commented``; this one is the desks'
#: own record, and no adapter derives it.
DIRECTED_TYPE = "principal.directed"


def direction_refusal(*, sub_contact: str, worker: str, refs: dict,
                      line: str) -> str:
    """Why this direction event stands outside the form, in
    plain words, or "" where it stands inside it (issue
    #1082): a direction event states who the Author directed
    (a desk in ``sub_contact``, or a worker in ``worker``),
    at what (the work's reference in ``refs`` — an
    ``issue_ref``, or an issue or PR number), and its
    summary in the ``line`` field, authored by the receiving
    desk in the viewer line's discipline. The envelope
    raises this refusal and the publish doors name it, so
    the form stands in one place. (The line's word limit is
    the standing check every event passes, not this one's.)"""
    if not sub_contact and not worker:
        return (
            "a direction event names who the Author directed — a desk "
            "(--desk) or a worker (--worker); this one names neither, "
            "and a direction at no one is not a direction"
        )
    if not (refs.get("issue_ref") or refs.get("issue") or refs.get("pr")):
        return (
            "a direction event names the work it was aimed at — an "
            "issue reference (--issue-ref GameRight#1082, or --issue / "
            "--pr with --repo); this one carries no reference, and a "
            "direction at nothing is not a direction"
        )
    if not line.strip():
        return (
            "a direction event carries its summary in the receiving "
            "desk's own words (--line, at most 15 words of plain "
            "language) — never raw chat text; this one carries none, "
            "and an unsummarised direction is not recorded"
        )
    return ""


#: The deployment's display timezone: signals render their times
#: in it, always with the zone named (§4.5 provenance). A
#: deployment declares its zone in its configuration
#: (deployment.json's `display_tz`, applied by
#: configure_display_tz when a deployment is loaded); a deployment
#: that declares none renders in UTC.
_display_tz = ZoneInfo("UTC")


def configure_display_tz(name: str) -> None:
    """Apply the deployment's declared display timezone."""
    global _display_tz
    _display_tz = ZoneInfo(name)


def display_tz() -> ZoneInfo:
    return _display_tz


class UnknownSchema(Exception):
    """An envelope whose schema this build cannot read. The router
    dead-letters these loudly instead of half-parsing them (§12)."""


def hash_record(record: dict) -> str:
    """SHA-256 of a source record's canonical JSON."""
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def format_ts(ts: float) -> str:
    """An epoch timestamp rendered for a signal line, zone named."""
    return datetime.fromtimestamp(ts, _display_tz).strftime("%Y-%m-%d %H:%M:%S %Z")


@dataclass(frozen=True)
class Event:
    type: str
    occurred_at: float
    observed_at: float
    provenance: str
    source_key: str
    source_hash: str
    ingress: str = ""
    sub_contact: str = ""
    worker: str = ""
    repo: str = ""
    refs: dict = field(default_factory=dict)
    summary: str = ""
    line: str = ""
    #: The worker's work label (#951): the worker's own words
    #: for the work in its hands, carried on its started
    #: movement (the script reader derives it from the worker's
    #: own task brief). The board states a worker's name
    #: from it where it stands; the raw session identifier is
    #: for joins in the feed, never for a viewer's eye.
    label: str = ""
    #: The worker's GUIP phase (#1079): the step of the work
    #: loop the worker states it stands in, one of PHASES,
    #: carried on its lifecycle movements. Stated by the worker
    #: alone; an event that carries none states nothing, and
    #: no reader upgrades a silence into a claim.
    phase: str = ""
    #: The worker's door (#1157, re-derived by #1229): a
    #: door of the carried map — the door the work's address
    #: resolves to — carried on its lifecycle movements.
    #: Stated by the dispatcher and resolved against the
    #: standing tree's map at the wrapper, or derived by
    #: the script reader where the worker's brief states
    #: one in the same form; an event that carries none
    #: states nothing, and no reader infers a door the
    #: supply did not resolve.
    door: str = ""
    schema: int = SCHEMA_VERSION
    event_id: str = ""

    def __post_init__(self) -> None:
        if self.provenance not in PROVENANCES:
            raise ValueError(f"provenance must be one of {PROVENANCES}: {self.provenance!r}")
        if self.schema != SCHEMA_VERSION:
            raise UnknownSchema(f"event schema {self.schema}, this build reads {SCHEMA_VERSION}")
        if self.phase and self.phase not in PHASES:
            raise ValueError(
                f"a worker's phase is one of {PHASES}: {self.phase!r} — "
                "the loop states four steps, and a phase outside "
                "them is refused rather than carried under a name the "
                "record does not hold"
            )
        if self.door:
            refusal = door_refusal(self.door)
            if refusal:
                raise ValueError(refusal)
        if self.type == DIRECTED_TYPE:
            refusal = direction_refusal(
                sub_contact=self.sub_contact, worker=self.worker,
                refs=self.refs, line=self.line)
            if refusal:
                raise ValueError(refusal)
        if self.line.strip() and line_word_count(self.line) > LINE_WORD_LIMIT:
            raise ValueError(
                f"a viewer line is at most {LINE_WORD_LIMIT} words: "
                f"this one carries {line_word_count(self.line)} — the line is "
                "refused, never trimmed, so the words on the board stay the author's"
            )
        if not self.event_id:
            object.__setattr__(self, "event_id", self._derive_id())

    def _derive_id(self) -> str:
        material = {
            "type": self.type,
            "source_key": self.source_key,
            "source_hash": self.source_hash,
            "occurred_at": self.occurred_at,
        }
        return hash_record(material)

    @property
    def dedupe_key(self) -> str:
        """The identity the router dedupes on: the same source
        movement, seen by any intake path, keys identically."""
        return f"{self.type}|{self.source_key}"

    def canonical(self) -> str:
        data = asdict(self)
        # An event that carries no authored line canonicalizes
        # exactly as it did before the field existed, so every
        # event already chained in a standing journal verifies
        # byte-identically; an authored line is part of its own
        # event's chained record.
        if not self.line:
            data.pop("line", None)
        if not self.label:
            data.pop("label", None)
        if not self.phase:
            data.pop("phase", None)
        if not self.door:
            data.pop("door", None)
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        schema = data.get("schema", SCHEMA_VERSION)
        if schema != SCHEMA_VERSION:
            raise UnknownSchema(f"event schema {schema}, this build reads {SCHEMA_VERSION}")
        known = {name for name in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in known})


def make_event(
    type: str,
    *,
    occurred_at: float,
    observed_at: float,
    provenance: str,
    source_key: str,
    source_record: dict | None = None,
    source_hash: str = "",
    **fields,
) -> Event:
    """Build an event, hashing the source record when one is given."""
    if source_record is not None:
        source_hash = hash_record(source_record)
    return Event(
        type=type,
        occurred_at=occurred_at,
        observed_at=observed_at,
        provenance=provenance,
        source_key=source_key,
        source_hash=source_hash,
        **fields,
    )
```

## packages/gameright-signal/src/gameright/signal/emit.py

```python
"""The dispatch/finish wrapper (plan §3.3; issue #1018): the
shipped producer of the runtime adapter's emission log.

One act, run by a desk at the moment of movement — the same act
that dispatches a worker or closes one out appends one record,
in the adapter's contract shape, to the deployment's emissions
file (``emissions.jsonl`` beside the deployment's configuration,
or a file named outright):

    {"act": "started" | "finished",
     "worker": {the WorkerRecord the wrapper reports},
     "proof_ref": "the finish's proof (finished only)"}

The runtime adapter's emissions intake tails that file and
derives the event; the journal's dedupe on the derived key is
the backstop if a record is ever appended twice.

The worker's own viewer line is part of the act, as the
deployment form stated it under #951: required on both
acts, at most the envelope's limit, refused over it and never
trimmed — an emission without its line is incomplete, and the
refusal names what is missing or the count it carries.

The worker's GUIP phase (#1079) is the act's optional half:
stated with ``--phase`` where the worker knows the step it
stands in — the started states the step it takes the work up
in, a finished the step the work ended in — and refused in
plain words where the named step is not one of the loop's
four. An emission without one is complete as it stands; the
wrapper states nothing on a silent worker's behalf.

The worker's door (#1157, re-derived by #1229) is the act's
other optional half: a door of the carried map
(``design/routes.yaml``) — the door the work's address
resolves to — stated with ``--door`` by the dispatching
desk on both acts, as the door's name or as the
``door.job`` address the work was dispatched under. The
wrapper resolves the statement against the standing tree's
map (``doorresolve``): a statement that resolves rides the
record as the door alone; a statement a standing map does
not declare is refused in plain words and nothing is
written; where no map stands, the statement cannot
resolve, the emission lands carrying no door, and the
act's own lines say so. The name's form stands under the
envelope's grammar (``door_refusal``) before any of it.
An emission without one is complete as it stands; the
wrapper names no door on a silent desk's behalf.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from gameright.core.found import Found

from .doorresolve import resolve_stated_door
from .envelope import LINE_WORD_LIMIT, PHASES, door_refusal, line_word_count
from .sources import WorkerRecord


def run_emit(args) -> Found:
    kind = str(getattr(args, "kind", "") or "")
    if kind not in ("started", "finished"):
        return Found(
            lines=[f"name the act: started or finished (got {kind!r})"],
            status="FAIL", fields={"ok": False})
    worker_id = str(getattr(args, "worker", "") or "")
    if not worker_id:
        return Found(
            lines=["name the worker (--worker ID)"],
            status="FAIL", fields={"ok": False})
    line = str(getattr(args, "line", "") or "")
    if not line.strip():
        return Found(
            lines=["refused: this emission carries no viewer line — a wrapper "
                   "emission without its line is incomplete (#951). Write the "
                   "line in plain words (at most "
                   f"{LINE_WORD_LIMIT}) and emit again."],
            status="FAIL", fields={"ok": False, "reason": "no viewer line"})
    phase = str(getattr(args, "phase", "") or "")
    if phase and phase not in PHASES:
        return Found(
            lines=[f"refused: a worker's phase is one of "
                   f"{', '.join(PHASES)}; this one names {phase!r}. State "
                   "the step the work stands in, or state none."],
            status="FAIL", fields={"ok": False, "reason": "phase not stated", "phase": phase})
    door = str(getattr(args, "door", "") or "")
    door_note = ""
    if door:
        refusal = door_refusal(door)
        if refusal:
            return Found(
                lines=[f"refused: {refusal}."],
                status="FAIL", fields={"ok": False, "reason": "door refused", "door": door})
        stated = door
        door, refusal, door_note = resolve_stated_door(
            stated, str(getattr(args, "root", "") or ""))
        if refusal:
            return Found(
                lines=[f"refused: {refusal}."],
                status="FAIL", fields={"ok": False, "reason": "door unresolved", "door": stated})
    words = line_word_count(line)
    if words > LINE_WORD_LIMIT:
        return Found(
            lines=[f"refused: a viewer line is at most {LINE_WORD_LIMIT} words; "
                   f"this one carries {words}. Shorten it in your own words — "
                   "the line is never trimmed for you."],
            status="FAIL", fields={"ok": False, "reason": "line over limit", "words": words})

    path = getattr(args, "file", None)
    deployment = getattr(args, "deployment", None)
    if not path and deployment:
        path = str(Path(deployment) / "emissions.jsonl")
    if not path:
        return Found(
            lines=["name the emissions file (--file PATH or --deployment DIR)"],
            status="FAIL", fields={"ok": False})

    now = time.time()
    started_at = float(getattr(args, "started_at", 0.0) or now)
    finished_at = None
    if kind == "finished":
        finished_at = float(getattr(args, "finished_at", 0.0) or now)
    worker = WorkerRecord(
        worker_id=worker_id,
        sub_contact=str(getattr(args, "desk", "") or ""),
        issue_ref=str(getattr(args, "issue", "") or ""),
        state="finished" if kind == "finished" else "running",
        started_at=started_at,
        last_heartbeat=started_at,
        finished_at=finished_at,
        line=line,
        label=str(getattr(args, "label", "") or "") if kind == "started" else "",
        phase=phase,
        door=door,
        parent=str(getattr(args, "parent", "") or ""),
    )
    record = {"act": kind, "worker": worker.record_dict(),
              "proof_ref": str(getattr(args, "proof", "") or "") if kind == "finished" else ""}
    target = Path(path)
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    lines = [f"emitted {kind}: {worker_id} ({worker.issue_ref}) -> {target}"]
    if door_note:
        lines.append(door_note)
    return Found(
        lines=lines,
        status="PASS", fields={"ok": True, "kind": kind, "worker": worker_id,
                                "file": str(target), "door": door},
    )
```

## packages/gameright-signal/src/gameright/signal/definitions.py

```python
"""The signal group's command definitions.

This package registers through the ``gameright.commands`` entry
point (see this package's pyproject) — core discovers and merges
these definitions with every other installed provider; nothing here
is imported by core, and an install without this distribution has
no signal group. That is the module's excludability, in the
registry's own mechanism.
"""

from __future__ import annotations

from gameright.core.definitions import register_about
from gameright.core.registry import Arg, Command, Registry

HANDLERS = "gameright.signal.commands"


def _cmd(name: str, help_text: str, handler: str, args: tuple = ()) -> Command:
    return Command(name=name, group="signal", help=help_text, handler=f"{HANDLERS}:{handler}", args=args)


def register(registry: Registry) -> None:
    register_about(registry, "signal")
    registry.register(_cmd(
        "setup",
        "Stand up a signaling deployment from the package's own routes (with no --root: print the steps).",
        "setup_cmd",
        args=(
            Arg("root", help="Deployment directory to lay down."),
            Arg("repos", help="Comma-separated repos to watch, e.g. owner/repo,owner/repo."),
            Arg("agents", help="Comma-separated agent names to issue the first publish tokens for (default: orchestrator)."),
            Arg("port", type="int", default=<held: endpoint port>, help="Endpoint port (default <held: endpoint port>)."),
            Arg("host", help="Endpoint host (default <held: endpoint host>)."),
            Arg("tz", help="The deployment's display timezone, an IANA name (default: UTC; signal times render in it)."),
            Arg("flag-receiver", help="The receiver flag signals route to — the deployment's flag-owning desk (default: flag-desk)."),
            Arg("journal-backend", help="Journal store: sqlite (the default) or postgres, the optional server backend (issue #1091)."),
            Arg("journal-dsn", help="The Postgres DSN (with --journal-backend postgres); may instead come from the GAMERIGHT_JOURNAL_DSN environment variable. Written to deployment.json; never printed."),
        ),
    ))
    registry.register(_cmd(
        "serve",
        "Run a deployment's publish endpoint and GitHub webhook receiver.",
        "serve_cmd",
        args=(
            Arg("deployment", help="Deployment directory (reads its deployment.json)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("tokens", help="Token file path (without --deployment)."),
            Arg("webhook-secret", help="GitHub webhook secret (without --deployment)."),
            Arg("port", type="int", default=<held: endpoint port>, help="Endpoint port (default <held: endpoint port>)."),
            Arg("host", help="Endpoint host (default <held: endpoint host>)."),
        ),
    ))
    registry.register(_cmd(
        "publish",
        "Publish one movement event — to a deployment endpoint (--url + --token) or straight into a journal.",
        "publish_cmd",
        args=(
            Arg("type", kind="positional", help="Event type, e.g. worker.started."),
            Arg("summary", help="One-line summary of the movement."),
            Arg("line", help="The worker's own viewer line: plain language for an outside viewer, at most 15 words, written by the worker doing the work at the moment of movement (issue #951). Over the limit the line is refused, never trimmed."),
            Arg("repo", help="Repo the movement belongs to, owner/name."),
            Arg("issue", type="int", help="Issue number the movement references."),
            Arg("pr", type="int", help="PR number the movement references."),
            Arg("issue-ref", help="The work's reference in the desks' form, e.g. GameRight#951 (carried as the record's issue_ref)."),
            Arg("desk", help="The desk the movement names (the envelope's sub_contact) — for a direction event (type principal.directed, issue #1082), the desk the Author directed."),
            Arg("worker", help="The worker the movement names — for a direction event, the worker the Author directed, where the direction was aimed at one."),
            Arg("source-key", help="The source record's identity (default: a CLI-stamped key)."),
            Arg("ingress", help="Ingress name for a direct journal publish (default: cli)."),
            Arg("url", help="Deployment endpoint base URL (with --token)."),
            Arg("token", help="This agent's publish token (with --url)."),
            Arg("deployment", help="Deployment directory (for a direct journal publish)."),
            Arg("journal", help="Journal path (for a direct journal publish)."),
        ),
    ))
    registry.register(_cmd(
        "emit",
        "The dispatch/finish wrapper: append one worker emission record to a deployment's emissions file, for the runtime adapter's intake.",
        "emit_cmd",
        args=(
            Arg("kind", kind="positional", help="started | finished — the wrapper act being reported."),
            Arg("worker", help="The worker's id."),
            Arg("issue", help="The work's anchor, e.g. GameRight#951 (carried as the record's issue_ref)."),
            Arg("desk", help="The emitting desk's board name (the envelope's sub_contact)."),
            Arg("line", help="The worker's own viewer line: plain language, at most 15 words, required — refused without one, never trimmed."),
            Arg("label", help="The worker's work label, its own words for the work in its hands (started only)."),
            Arg("phase", help="The worker's GUIP phase, stated by the worker itself: gather | understand | implement | prove (issue #1079)."),
            Arg("door", help="The worker's door: a door of the carried map (design/routes.yaml) — the door the work's address resolves to — stated as the door's name or as the door.job address the work was dispatched under; the wrapper resolves it against the standing tree's map and carries the door alone (issues #1157, #1229)."),
            Arg("parent", help="The worker that spawned this one, where the record knows it."),
            Arg("proof", help="The finish's proof reference (finished only)."),
            Arg("started-at", type="float", help="The start's epoch moment (finished: the start it closes; default: now)."),
            Arg("finished-at", type="float", help="The finish's epoch moment (finished only; default: now)."),
            Arg("file", help="The emissions file to append to."),
            Arg("deployment", help="Deployment directory (the emissions file is its emissions.jsonl)."),
            Arg("root", help="The tree whose carried map (design/routes.yaml) the stated door resolves against (default: the nearest tree carrying the map over the working directory)."),
        ),
    ))
    registry.register(_cmd(
        "tail",
        "Read the journal: events in order, dead letters named, the chain verified.",
        "tail_cmd",
        args=(
            Arg("deployment", help="Deployment directory."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("from-seq", type="int", default=1, help="First sequence to read (default 1)."),
            Arg("limit", type="int", default=50, help="Max events to print (default 50)."),
        ),
    ))
    registry.register(_cmd(
        "census",
        "The lost-waits census over the named repos' live boards.",
        "census_cmd",
        args=(Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo."),),
    ))
    registry.register(_cmd(
        "board-reconcile",
        "The board-state reconciler (issue #1140): one run over the named repos' boards — the reconcile set (blocked labels whose bars have discharged) and the flag set (judgment cases), reported; under --apply, acted and posted. Under --apply with a journal named, the flags are also emitted into the journal as events and routed (issue #1183).",
        "board_reconcile_cmd",
        args=(
            Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo."),
            Arg("grace-hours", type="float", help="The untriaged-filing grace window in hours (default 24)."),
            Arg("apply", kind="flag", help="Act the plan: remove the discharged blocked labels, record the acts, post the flags — and, with a journal named, emit the flags as journal events. Without it the run only reports."),
            Arg("deployment", help="Deployment directory (for the emission's journal, inbox, and board_desks record)."),
            Arg("journal", help="Journal path for the emission (without --deployment)."),
            Arg("desks", help="Board-desks record file (JSON: repo -> the owning desk's name); default: the deployment's board_desks."),
            Arg("state", help="Flag latch state file (default: board-flag-state.json beside the deployment or journal)."),
            Arg("inbox", help="Signal inbox JSONL for the routed flags (default: the deployment's)."),
        ),
    ))
    registry.register(_cmd(
        "metrics",
        "The four measures over a deployment's journal and signal record (latency, lost waits, coverage, cost per landing).",
        "metrics_cmd",
        args=(
            Arg("deployment", help="Deployment directory."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("inbox", help="Signal inbox JSONL (default: the deployment's)."),
            Arg("repos", help="Comma-separated repos — when given, the lost-waits census joins the measures."),
        ),
    ))
    registry.register(_cmd(
        "staffing",
        "The pool-staffing signal (issue #1056): one evaluation — fire when a pool's open worker set stands below its standing order with buildable work unstaffed.",
        "staffing_cmd",
        args=(
            Arg("deployment", help="Deployment directory (reads its journal, inbox, and staffing_pools)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("pools", help="Pools record file (JSON); default: the deployment's staffing_pools."),
            Arg("state", help="Episode state file (default: staffing-state.json beside the deployment or journal)."),
            Arg("inbox", help="Signal inbox JSONL (default: the deployment's)."),
        ),
    ))
    registry.register(_cmd(
        "handover",
        "Generate a seat's handover brief from the records alone.",
        "handover_cmd",
        args=(
            Arg("repos", help="Comma-separated repos to read."),
            Arg("deployment", help="Deployment directory (for the journal)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("sub-contact", help="The desk/sub-contact the brief is for."),
            Arg("worker", help="The worker the brief is for."),
            Arg("gates", help="Gates registry file to read gates from."),
        ),
    ))
    registry.register(Command(
        name="capture-review", group="signal",
        help="Capture the signaling page's review set: its named views — the scene at its three depths, a worker's flyout, the panel standing, every trigger's card, the panel expanded — photographed in one run at the Author's screen target (720x1600 device px), stamped with the build they are of, filed as one set with its manifest (issue #1238).",
        handler="gameright.signal.capturereview:capture_review",
        args=(
            Arg("set", required=True, help="The set's name: its folder under --out, swapped in whole when the run completes."),
            Arg("build", required=True, help="The build head (or state name) the captures are of: stamped on every capture and the set's manifest. With --root, a head given as a sha must match the tree's HEAD."),
            Arg("url", help="The page to capture (default: the published signaling page)."),
            Arg("root", help="A local build tree instead of a URL: its site/ is served on a loopback port and its signaling page captured, against the same live feed the page itself reads."),
            Arg("out", help="The review folder the sets land in (default: <held: local machine path>, the desk's standing capture folder)."),
            Arg("target", default="720x1600", help="The capture target in device pixels, WxH (default: 720x1600, the Author's screen target)."),
            Arg("dpr", type="int", default=2, help="The device pixel ratio the target is photographed at (default: 2); the target must divide by it exactly."),
            Arg("wait", type="int", default=700, help="Milliseconds to let the page settle after each state change before its capture (default: 700)."),
        ),
    ))
    registry.register(_cmd(
        "token",
        "Manage per-agent publish tokens: issue (shown once), revoke, list.",
        "token_cmd",
        args=(
            Arg("action", kind="positional", help="issue | revoke | list."),
            Arg("agent", help="Agent name (for issue/revoke)."),
            Arg("tokens", help="Token file path."),
            Arg("deployment", help="Deployment directory (reads its token file)."),
        ),
    ))
```

## packages/gameright-signal/src/gameright/signal/journal.py

```python
"""The event journal (plan §3.6): append-only storage for events.

The journal is **not** a state store. It records that things
happened, never what is true now; if it were deleted tomorrow the
house loses signal history and nothing else — truth lives in the
systems of record. That asymmetry is deliberate, and the API keeps
it: a journal offers ``append``, ``read``, ``tail``, ``count``,
``verify`` and ``health`` — no update, no delete, at any layer.

Every row carries a chain hash over the previous row's chain and
its own canonical envelope, so a shortened, reordered or edited
history fails ``verify`` instead of passing quietly. Three stores
implement the interface: SQLite and JSONL — the §13 item 1 pair,
settled by measuring both, the measurement and the decision
recorded in this package's README — and Postgres (GR #1091), the
optional server backend, whose appends NOTIFY so consumers LISTEN
instead of polling. SQLite stands as the default. The router and
the publish endpoint program against the interface, never
against a store.

Publish-endpoint authentication (§13 item 1, second half) is the
``TokenStore`` below: one bearer token per agent (per ingress),
stored only as a SHA-256 hash in a deployment-private file, verified
in constant time. A token names its agent on every event it
publishes — the envelope's ``ingress`` is the authenticated agent,
never a string the publisher merely claims.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from .envelope import Event, UnknownSchema

try:  # POSIX file locking for the JSONL store's cross-process appends.
    import fcntl
except ImportError:  # pragma: no cover - the house deployment is POSIX
    fcntl = None


@dataclass
class VerifyResult:
    ok: bool
    checked: int
    first_bad_seq: int | None = None
    detail: str = ""


@dataclass
class AppendResult:
    """The append contract (the desk's ruling on #952): append is
    **idempotent on the dedupe key**. Duplicate delivery is normal
    traffic in a two-intake-path design, so append reports
    inserted-or-duplicate and never raises on a duplicate — the
    router's dedupe reads this result. A raise at append would turn
    the reconciliation path into an error path for doing its job."""

    seq: int
    inserted: bool


@dataclass
class ReadResult:
    """A journal read: the events, plus any rows that could not be
    read as events (an unknown schema, a torn line) — surfaced as
    dead letters, never silently skipped (§12)."""

    events: list[tuple[int, Event]] = field(default_factory=list)
    dead_letters: list[tuple[int, str]] = field(default_factory=list)


def _chain(prev_chain: str, event: Event) -> str:
    return hashlib.sha256(f"{prev_chain}|{event.canonical()}".encode("utf-8")).hexdigest()


GENESIS = "genesis"


@dataclass
class HealthResult:
    """The health answer's facts (GR #1346): the journal's size,
    and the chain's standing as the incremental frontier has
    verified it. The frontier's position and the moment it last
    advanced ride along, so the answer states its own staleness
    in numbers instead of implying a whole-journal walk it did
    not do."""

    events: int
    chain_ok: bool
    chain_verified_through: int
    chain_verified_at: float
    chain_first_bad_seq: int | None = None
    chain_detail: str = ""


#: The most rows one health answer verifies on its own call
#: (GR #1346): bounded, so an answer's cost is a constant, not
#: the journal's size. In steady state the rows appended since
#: the last answer are a handful, and the serving path's pump
#: keeps the frontier at the head besides — an answer's own
#: advance is normally zero rows.
HEALTH_ADVANCE_BUDGET = 2048

#: The serving pump's slice (GR #1346): the rows one pump pass
#: verifies while the frontier stands behind the head.
PUMP_ADVANCE_CHUNK = 8192


class ChainFrontier:
    """The chain's verification, incremental (GR #1346).

    ``verify`` walks the whole journal — the audit act, kept:
    the CLI, the setup check and the reconciler call it, and a
    shortened or edited history fails it whole. The health path
    cannot pay that walk per answer at live scale (measured:
    the walk is the answer's whole cost — 11.5s over a
    90,000-row journal on the desk's VM, ~7.5s a call on the
    live endpoint at the same size, ~19s a call under the live
    request mix in GR #1315's series), so the
    frontier walks it once, in bounded slices: each advance
    verifies the next rows after the frontier and moves it, and
    a row is re-verified exactly once, shortly after it lands.
    A failure latches — an append-only history's break never
    heals — with the first bad seq named. The frontier's
    position is part of the health answer, so what has and has
    not been re-verified is stated, never implied. Rows past
    the frontier are not unattested: the append path chained
    each over the head it re-read inside its own transaction
    (the #983 discipline) — the frontier is the audit catching
    up at a bounded pace, off the answer's path."""

    def __init__(self) -> None:
        self.through = 0
        self.prev = GENESIS
        self.ok = True
        self.first_bad_seq: int | None = None
        self.detail = ""
        self.verified_at = 0.0
        self._lock = threading.Lock()

    def advance_rows(self, rows) -> int:
        """Verify the next slice of stored rows — (seq, envelope
        text, stored chain) in seq order, starting after the
        frontier; a row whose envelope text is None stands
        unreadable. Returns how many rows the frontier moved
        over. Rows at or behind the frontier are skipped, so
        overlapping slices from concurrent advances are safe:
        the walk is serialized here and ``prev`` always names
        the last row the frontier stands over."""
        with self._lock:
            if not self.ok:
                return 0
            moved = 0
            for seq, envelope_text, chain in rows:
                if seq <= self.through:
                    continue
                event = None
                unreadable = "unreadable row"
                if envelope_text is not None:
                    try:
                        event = Event.from_dict(json.loads(envelope_text))
                    except (UnknownSchema, ValueError, TypeError) as exc:
                        unreadable = f"unreadable row: {exc}"
                if event is None:
                    self.ok = False
                    self.first_bad_seq = seq
                    self.detail = unreadable
                    break
                if _chain(self.prev, event) != chain:
                    self.ok = False
                    self.first_bad_seq = seq
                    self.detail = "chain hash mismatch — history altered or reordered"
                    break
                self.prev = chain
                self.through = seq
                moved += 1
            if moved:
                self.verified_at = time.time()
            return moved

    def result(self, events: int) -> HealthResult:
        with self._lock:
            return HealthResult(
                events, self.ok, self.through, self.verified_at,
                self.first_bad_seq, self.detail,
            )


class SqliteJournal:
    """The settled store (§13 item 1): SQLite in WAL mode with full
    synchronous commits — stdlib, single-file, safe for concurrent
    ingress (WAL readers never block the writer; appends serialize
    on the write lock with a busy timeout)."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(str(self.path), timeout=30.0, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=FULL")
        self._db.execute("PRAGMA busy_timeout=30000")
        self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL UNIQUE,
                dedupe_key TEXT NOT NULL,
                type TEXT NOT NULL,
                occurred_at REAL NOT NULL,
                observed_at REAL NOT NULL,
                provenance TEXT NOT NULL,
                repo TEXT NOT NULL,
                envelope TEXT NOT NULL,
                chain TEXT NOT NULL
            )
            """
        )
        self._db.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS events_dedupe ON events(dedupe_key)"
        )
        self._db.commit()
        row = self._db.execute("SELECT chain FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        self._last_chain = row[0] if row else GENESIS
        self._frontier = ChainFrontier()

    def append(self, event: Event) -> AppendResult:
        with self._lock:
            # GR #983's cure: the whole check-chain-insert runs in one
            # IMMEDIATE transaction, and the chain head is re-read
            # inside it. Two writer instances (or processes) on one
            # journal therefore serialize on the write lock, and each
            # append chains over the head the previous one committed
            # — never over this instance's snapshot, which is how two
            # writers used to fork the chain while dedupe held.
            self._db.execute("BEGIN IMMEDIATE")
            try:
                existing = self._db.execute(
                    "SELECT seq FROM events WHERE dedupe_key = ?", (event.dedupe_key,)
                ).fetchone()
                if existing is not None:
                    self._db.commit()
                    return AppendResult(int(existing[0]), False)
                head = self._db.execute(
                    "SELECT chain FROM events ORDER BY seq DESC LIMIT 1"
                ).fetchone()
                chain = _chain(head[0] if head else GENESIS, event)
            except Exception:
                self._db.rollback()
                raise
            try:
                cur = self._db.execute(
                    "INSERT INTO events (event_id, dedupe_key, type, occurred_at,"
                    " observed_at, provenance, repo, envelope, chain)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        event.event_id,
                        event.dedupe_key,
                        event.type,
                        event.occurred_at,
                        event.observed_at,
                        event.provenance,
                        event.repo,
                        event.canonical(),
                        chain,
                    ),
                )
                self._db.commit()
            except Exception:
                # A concurrent writer won the dedupe key between the
                # check and the insert: that is a duplicate, reported
                # as one — never a raise.
                self._db.rollback()
                existing = self._db.execute(
                    "SELECT seq FROM events WHERE dedupe_key = ?", (event.dedupe_key,)
                ).fetchone()
                if existing is not None:
                    return AppendResult(int(existing[0]), False)
                raise
            self._last_chain = chain
            return AppendResult(int(cur.lastrowid), True)

    def _rows(self, sql: str, params: tuple = ()) -> ReadResult:
        result = ReadResult()
        for seq, envelope_text in self._db.execute(sql, params):
            try:
                result.events.append((seq, Event.from_dict(json.loads(envelope_text))))
            except (UnknownSchema, ValueError, TypeError) as exc:
                result.dead_letters.append((seq, f"{type(exc).__name__}: {exc}"))
        return result

    def read(self, from_seq: int = 1, limit: int | None = None) -> ReadResult:
        sql = "SELECT seq, envelope FROM events WHERE seq >= ? ORDER BY seq"
        params: tuple = (from_seq,)
        if limit is not None:
            sql += " LIMIT ?"
            params = (from_seq, limit)
        with self._lock:
            return self._rows(sql, params)

    def tail(self, n: int = 50) -> ReadResult:
        with self._lock:
            result = self._rows(
                "SELECT seq, envelope FROM events ORDER BY seq DESC LIMIT ?", (n,)
            )
        result.events.reverse()
        return result

    def read_window(self, since: float, page: int = 4096) -> ReadResult:
        """The serving route's read (the §13 settlement's tail-window
        build): the events at or after ``since``, gathered by tail
        pages widening from the head until the page's oldest event
        passes the window's start (or the page covers the journal),
        then filtered to the window. Cost tracks the window's size,
        not the journal's — the stated form on #969."""
        n = page
        while True:
            result = self.tail(n)
            if len(result.events) < n or not result.events:
                break
            if min(ev.occurred_at for _, ev in result.events) <= since:
                break
            n *= 2
        result.events = [(s, ev) for s, ev in result.events if ev.occurred_at >= since]
        return result

    def count(self) -> int:
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM events").fetchone()[0])

    def verify(self) -> VerifyResult:
        with self._lock:
            rows = self._db.execute("SELECT seq, envelope, chain FROM events ORDER BY seq").fetchall()
        prev = GENESIS
        for seq, envelope_text, chain in rows:
            try:
                event = Event.from_dict(json.loads(envelope_text))
            except (UnknownSchema, ValueError, TypeError) as exc:
                return VerifyResult(False, seq - 1, seq, f"unreadable row: {exc}")
            if _chain(prev, event) != chain:
                return VerifyResult(False, seq - 1, seq, "chain hash mismatch — history altered or reordered")
            prev = chain
        return VerifyResult(True, len(rows), None, "chain intact")

    def _chain_rows(self, after_seq: int, limit: int) -> list:
        """The frontier's bounded fetch: the stored rows after
        ``after_seq``, at most ``limit`` of them, in seq order.
        The fetch is the only part under the journal lock; the
        walk itself runs outside it."""
        with self._lock:
            return self._db.execute(
                "SELECT seq, envelope, chain FROM events WHERE seq > ?"
                " ORDER BY seq LIMIT ?",
                (after_seq, limit),
            ).fetchall()

    def advance_verification(self, max_rows: int) -> int:
        """Move the chain frontier forward over at most
        ``max_rows`` unverified rows (GR #1346); returns how
        many rows it moved over."""
        if not self._frontier.ok:
            return 0
        rows = self._chain_rows(self._frontier.through, max_rows)
        return self._frontier.advance_rows(rows)

    def health(self) -> HealthResult:
        """The health answer's facts (GR #1346): the count is
        the bounded probe — a store that cannot answer it does
        not answer health either, and the raise says so — and
        the chain's standing is the frontier's, advanced by at
        most HEALTH_ADVANCE_BUDGET rows on this call."""
        events = self.count()
        self.advance_verification(HEALTH_ADVANCE_BUDGET)
        return self._frontier.result(events)

    def close(self) -> None:
        with self._lock:
            self._db.close()


#: The leading keywords of a psycopg keyword conninfo — the DSN's
#: second named form (``host=… dbname=…``), the form
#: ``conninfo.make_conninfo`` itself produces. A journal reference
#: opening with one of these assignments names the Postgres store
#: as surely as a ``postgres://`` URI does; before the cure the
#: conninfo form fell through to the JSONL store — a silent
#: misroute on setup's own path, which opens through here.
_CONNINFO_HEADS = (
    "host", "hostaddr", "port", "dbname", "user", "password",
    "passfile", "connect_timeout", "options", "application_name",
    "sslmode", "sslcert", "sslkey", "sslrootcert", "service",
    "target_session_attrs", "load_balance_hosts", "channel_binding",
    "gssencmode", "krbsrvname",
)
_CONNINFO_HEAD = re.compile(
    r"^(?:" + "|".join(_CONNINFO_HEADS) + r")\s*=", re.IGNORECASE
)


def journal_backend_for(target: str | Path) -> str:
    """The store a journal reference names — ``"postgres"``,
    ``"sqlite"`` or ``"jsonl"`` — read from the reference alone,
    no store opened. A Postgres DSN in either of psycopg's forms
    (a ``postgres://``/``postgresql://`` URI, or a keyword conninfo
    opening with a known assignment) names the Postgres store; a
    ``.db``/``.sqlite``/``.sqlite3`` path the settled SQLite store;
    any other path the JSONL store. The store is the deployment's
    declared choice (§13 item 1); ``open_journal`` opens what this
    verdict names."""
    text = str(target)
    if text.startswith(("postgres://", "postgresql://")) or _CONNINFO_HEAD.match(text):
        return "postgres"
    if Path(text).suffix in (".db", ".sqlite", ".sqlite3"):
        return "sqlite"
    return "jsonl"


def open_journal(path: str | Path):
    """Open the journal the deployment declares, as
    ``journal_backend_for`` names it: the Postgres backend
    (GR #1091) for a DSN in either form, the settled SQLite store
    for a ``.db``/``.sqlite`` path, the JSONL store otherwise.
    The interface is identical either way."""
    backend = journal_backend_for(path)
    if backend == "postgres":
        from .journal_postgres import PostgresJournal

        return PostgresJournal(str(path))
    p = Path(path)
    if backend == "sqlite":
        return SqliteJournal(p)
    from .journal_jsonl import JsonlJournal

    return JsonlJournal(p)
```

## packages/gameright-signal/src/gameright/signal/journal_jsonl.py

```python
"""The JSONL journal store (§13 item 1): one canonical envelope
per line, appended under an exclusive file lock with an fsync per
append. The §13 measurement settled SQLite as the journal store;
this is the export/interchange form — and a store in its own
right for deployments that want a text file. Split from
journal.py at the file cap: the two stores and the token store
are separate joints behind one journal interface.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX
    fcntl = None  # type: ignore[assignment]

from .envelope import Event, UnknownSchema
from .journal import (
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    AppendResult,
    ChainFrontier,
    HealthResult,
    ReadResult,
    VerifyResult,
    _chain,
)


class JsonlJournal:
    """The measured alternative (§13 item 1): one canonical envelope
    per line, appended under an exclusive file lock with an fsync per
    append. Kept as the journal's export/interchange form and as a
    store in its own right for deployments that want a text file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)
        self._lock = threading.Lock()
        self._last_chain = GENESIS
        self._count = 0
        self._frontier = ChainFrontier()
        self._refresh_tail()

    def _lines(self) -> list[str]:
        return self.path.read_text(encoding="utf-8").splitlines()

    def _refresh_tail(self) -> None:
        lines = [ln for ln in self._lines() if ln.strip()]
        self._count = len(lines)
        if lines:
            try:
                self._last_chain = json.loads(lines[-1])["chain"]
            except (ValueError, KeyError):
                self._last_chain = GENESIS

    def append(self, event: Event) -> AppendResult:
        with self._lock:
            with open(self.path, "a+", encoding="utf-8") as fh:
                if fcntl is not None:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
                fh.seek(0)
                lines = [ln for ln in fh.read().splitlines() if ln.strip()]
                for idx, line in enumerate(lines, start=1):
                    try:
                        seen = json.loads(line)["event"]
                    except (ValueError, KeyError):
                        continue
                    if f"{seen.get('type')}|{seen.get('source_key')}" == event.dedupe_key:
                        return AppendResult(idx, False)
                prev = GENESIS
                if lines:
                    try:
                        prev = json.loads(lines[-1])["chain"]
                    except (ValueError, KeyError):
                        prev = GENESIS
                chain = _chain(prev, event)
                row = {"seq": len(lines) + 1, "chain": chain, "event": event.to_dict()}
                fh.seek(0, os.SEEK_END)
                fh.write(json.dumps(row, sort_keys=True) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
                self._last_chain = chain
                self._count = len(lines) + 1
                return AppendResult(self._count, True)

    def read(self, from_seq: int = 1, limit: int | None = None) -> ReadResult:
        result = ReadResult()
        taken = 0
        for idx, line in enumerate(self._lines(), start=1):
            if idx < from_seq or not line.strip():
                continue
            if limit is not None and taken >= limit:
                break
            try:
                row = json.loads(line)
                result.events.append((idx, Event.from_dict(row["event"])))
            except (UnknownSchema, ValueError, TypeError, KeyError) as exc:
                result.dead_letters.append((idx, f"{type(exc).__name__}: {exc}"))
            taken += 1
        return result

    def tail(self, n: int = 50) -> ReadResult:
        total = self.count()
        return self.read(from_seq=max(1, total - n + 1))

    def read_window(self, since: float, page: int = 4096) -> ReadResult:
        """The serving route's read, in this store's form — the same
        widening tail-page walk as the settled store's (see
        SqliteJournal.read_window), over the file's lines."""
        n = page
        while True:
            result = self.tail(n)
            if len(result.events) < n or not result.events:
                break
            if min(ev.occurred_at for _, ev in result.events) <= since:
                break
            n *= 2
        result.events = [(s, ev) for s, ev in result.events if ev.occurred_at >= since]
        return result

    def count(self) -> int:
        return len([ln for ln in self._lines() if ln.strip()])

    def verify(self) -> VerifyResult:
        prev = GENESIS
        checked = 0
        for idx, line in enumerate(self._lines(), start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                event = Event.from_dict(row["event"])
            except (UnknownSchema, ValueError, TypeError, KeyError) as exc:
                return VerifyResult(False, checked, idx, f"unreadable row: {exc}")
            if _chain(prev, event) != row.get("chain"):
                return VerifyResult(False, checked, idx, "chain hash mismatch — history altered or reordered")
            prev = row["chain"]
            checked += 1
        return VerifyResult(True, checked)

    def _chain_rows(self, after_seq: int, limit: int) -> list:
        """The frontier's bounded fetch (GR #1346): the stored
        rows after ``after_seq`` — a row's seq is its line's
        position, as ``verify`` walks them — at most ``limit``
        of them, in order. A line that does not parse as a row
        stands in the slice with no envelope, and the frontier
        reads it as unreadable, as ``verify`` does."""
        rows = []
        for idx, line in enumerate(self._lines(), start=1):
            if idx <= after_seq or not line.strip():
                continue
            try:
                row = json.loads(line)
                rows.append((idx, json.dumps(row["event"]), row.get("chain")))
            except (ValueError, KeyError, TypeError):
                rows.append((idx, None, None))
            if len(rows) >= limit:
                break
        return rows

    def advance_verification(self, max_rows: int) -> int:
        """Move the chain frontier forward over at most
        ``max_rows`` unverified rows (GR #1346); returns how
        many rows it moved over."""
        if not self._frontier.ok:
            return 0
        rows = self._chain_rows(self._frontier.through, max_rows)
        return self._frontier.advance_rows(rows)

    def health(self) -> HealthResult:
        """The health answer's facts (GR #1346): the count is
        the bounded probe — a store that cannot answer it does
        not answer health either, and the raise says so — and
        the chain's standing is the frontier's, advanced by at
        most HEALTH_ADVANCE_BUDGET rows on this call."""
        events = self.count()
        self.advance_verification(HEALTH_ADVANCE_BUDGET)
        return self._frontier.result(events)

    def close(self) -> None:
        pass
```

## packages/gameright-signal/src/gameright/signal/journal_postgres.py

```python
"""The Postgres journal store (GR #1091): the journal's optional
server backend.

The store is a setup choice, named where the deployment
declares its journal (``deployment.json``'s ``journal`` entry, or
the ``--journal`` argument): a path names the settled SQLite
store (or the JSONL store); a ``postgres://`` DSN names this one.
**SQLite stands as the default.**

This backend's reason to exist is push. SQLite consumers poll
(the tailer, the pollers, the page's reads — unchanged under that
backend); a Postgres append NOTIFYs on the journal's channel, and
a consumer LISTENs (``subscribe``) instead of polling — the
SqlDependency shape in Postgres's native form, adopted rather
than emulated. The NOTIFY payload is named here: a compact
JSON object naming the appended row — ``seq``, ``event_id``,
``type`` — so a woken consumer reads from the seq it holds.

The contract is the journal interface, whole: append-only, the
chain hash over the previous row's chain and the event's canonical
envelope (the same ``_chain`` the other stores use, so a history
verifies identically under either backend), append idempotent on
the dedupe key. The #983 discipline carries over: dedupe check,
chain-head re-read and insert in one transaction, appends
serialized across processes by a transaction-scoped advisory
lock. The driver is psycopg 3, an optional dependency (the
package's ``postgres`` extra): this module imports without it,
and opening the store without it names the cure.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass

from . import stateview
from .envelope import Event, UnknownSchema
from .journal import (
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    AppendResult,
    ChainFrontier,
    HealthResult,
    ReadResult,
    VerifyResult,
    _chain,
)

#: The channel appends NOTIFY on — one channel per journal.
NOTIFY_CHANNEL = "gameright_journal"

#: The advisory lock serializing appends to one journal, held for
#: the append transaction only (the #983 cure, in Postgres form).
APPEND_LOCK_KEY = 0x47524A4E  # "GRJN"

#: The viewer samples as the jsonb the state functions read:
#: the standing samples from a floor (%s), in noted order.
_SAMPLES_JSON_SQL = (
    "(SELECT coalesce(jsonb_agg(jsonb_build_object("
    "'at', at, 'viewers', viewers) ORDER BY id), '[]'::jsonb) "
    "FROM viewer_samples WHERE at >= %s)"
)


@dataclass
class AppendNotice:
    """One NOTIFY payload, parsed: the appended row's identity."""

    seq: int
    event_id: str
    type: str


def _driver():
    try:
        import psycopg
    except ImportError as exc:  # pragma: no cover - the extra is the cure
        raise RuntimeError(
            "the Postgres journal backend needs the psycopg driver — install "
            "the postgres extra: pip install 'gameright-signal[postgres]'"
        ) from exc
    return psycopg


class PostgresJournal:
    """The optional server store: the journal contract over
    Postgres, with NOTIFY/LISTEN push on append."""

    def __init__(self, dsn: str):
        psycopg = _driver()
        self._dsn = dsn
        self._unique_violation = psycopg.errors.UniqueViolation
        self._lock = threading.Lock()
        self._db = psycopg.connect(dsn)
        self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                seq BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                event_id TEXT NOT NULL UNIQUE,
                dedupe_key TEXT NOT NULL,
                type TEXT NOT NULL,
                occurred_at DOUBLE PRECISION NOT NULL,
                observed_at DOUBLE PRECISION NOT NULL,
                provenance TEXT NOT NULL,
                repo TEXT NOT NULL,
                envelope TEXT NOT NULL,
                chain TEXT NOT NULL
            )
            """
        )
        self._db.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS events_dedupe ON events(dedupe_key)"
        )
        # The state view's schema (GR #1260): versioned with
        # the package, applied at open — every statement is
        # idempotent, so an open against a standing deployment
        # re-states the current build's form.
        for statement in stateview.SCHEMA_STATEMENTS:
            self._db.execute(statement)
        self._db.commit()
        self._frontier = ChainFrontier()

    def append(self, event: Event) -> AppendResult:
        with self._lock:
            db = self._db
            try:
                db.execute("SELECT pg_advisory_xact_lock(%s)", (APPEND_LOCK_KEY,))
                existing = db.execute(
                    "SELECT seq FROM events WHERE dedupe_key = %s", (event.dedupe_key,)
                ).fetchone()
                if existing is not None:
                    db.commit()
                    return AppendResult(int(existing[0]), False)
                head = db.execute(
                    "SELECT chain FROM events ORDER BY seq DESC LIMIT 1"
                ).fetchone()
                chain = _chain(head[0] if head else GENESIS, event)
                seq = db.execute(
                    "INSERT INTO events (event_id, dedupe_key, type, occurred_at,"
                    " observed_at, provenance, repo, envelope, chain)"
                    " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING seq",
                    (
                        event.event_id,
                        event.dedupe_key,
                        event.type,
                        event.occurred_at,
                        event.observed_at,
                        event.provenance,
                        event.repo,
                        event.canonical(),
                        chain,
                    ),
                ).fetchone()[0]
                # NOTIFY is delivered when the transaction commits,
                # so issuing it here wakes listeners exactly when
                # the row becomes readable.
                payload = json.dumps(
                    {"seq": int(seq), "event_id": event.event_id, "type": event.type},
                    sort_keys=True, separators=(",", ":"),
                )
                db.execute("SELECT pg_notify(%s, %s)", (NOTIFY_CHANNEL, payload))
                db.commit()
            except self._unique_violation:
                # A writer outside the advisory discipline won the
                # dedupe key: a duplicate, reported — never a raise.
                db.rollback()
                existing = db.execute(
                    "SELECT seq FROM events WHERE dedupe_key = %s", (event.dedupe_key,)
                ).fetchone()
                if existing is not None:
                    return AppendResult(int(existing[0]), False)
                raise
            except Exception:
                db.rollback()
                raise
            return AppendResult(int(seq), True)

    def _rows(self, sql: str, params: tuple = ()) -> ReadResult:
        result = ReadResult()
        for seq, envelope_text in self._db.execute(sql, params):
            try:
                result.events.append((seq, Event.from_dict(json.loads(envelope_text))))
            except (UnknownSchema, ValueError, TypeError) as exc:
                result.dead_letters.append((seq, f"{type(exc).__name__}: {exc}"))
        return result

    def read(self, from_seq: int = 1, limit: int | None = None) -> ReadResult:
        sql = "SELECT seq, envelope FROM events WHERE seq >= %s ORDER BY seq"
        params: tuple = (from_seq,)
        if limit is not None:
            sql += " LIMIT %s"
            params = (from_seq, limit)
        with self._lock:
            return self._rows(sql, params)

    def tail(self, n: int = 50) -> ReadResult:
        with self._lock:
            result = self._rows(
                "SELECT seq, envelope FROM events ORDER BY seq DESC LIMIT %s", (n,)
            )
        result.events.reverse()
        return result

    def read_window(self, since: float, page: int = 4096) -> ReadResult:
        """The serving route's read — the same widening tail-page
        walk as the settled store's (SqliteJournal.read_window)."""
        n = page
        while True:
            result = self.tail(n)
            if len(result.events) < n or not result.events:
                break
            if min(ev.occurred_at for _, ev in result.events) <= since:
                break
            n *= 2
        result.events = [(s, ev) for s, ev in result.events if ev.occurred_at >= since]
        return result

    def count(self) -> int:
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM events").fetchone()[0])

    def verify(self) -> VerifyResult:
        with self._lock:
            rows = self._db.execute(
                "SELECT seq, envelope, chain FROM events ORDER BY seq"
            ).fetchall()
        prev = GENESIS
        for seq, envelope_text, chain in rows:
            try:
                event = Event.from_dict(json.loads(envelope_text))
            except (UnknownSchema, ValueError, TypeError) as exc:
                return VerifyResult(False, seq - 1, seq, f"unreadable row: {exc}")
            if _chain(prev, event) != chain:
                return VerifyResult(False, seq - 1, seq, "chain hash mismatch — history altered or reordered")
            prev = chain
        return VerifyResult(True, len(rows), None, "chain intact")

    def _chain_rows(self, after_seq: int, limit: int) -> list:
        """The frontier's bounded fetch (GR #1346): the stored
        rows after ``after_seq``, at most ``limit`` of them, in
        seq order — fetched under the journal lock like every
        read on this connection; the walk runs outside it."""
        with self._lock:
            return self._db.execute(
                "SELECT seq, envelope, chain FROM events WHERE seq > %s"
                " ORDER BY seq LIMIT %s",
                (after_seq, limit),
            ).fetchall()

    def advance_verification(self, max_rows: int) -> int:
        """Move the chain frontier forward over at most
        ``max_rows`` unverified rows (GR #1346); returns how
        many rows it moved over."""
        if not self._frontier.ok:
            return 0
        rows = self._chain_rows(self._frontier.through, max_rows)
        return self._frontier.advance_rows(rows)

    def health(self) -> HealthResult:
        """The health answer's facts (GR #1346): the count is
        the bounded probe — a store that cannot answer it does
        not answer health either, and the raise says so — and
        the chain's standing is the frontier's, advanced by at
        most HEALTH_ADVANCE_BUDGET rows on this call."""
        events = self.count()
        self.advance_verification(HEALTH_ADVANCE_BUDGET)
        return self._frontier.result(events)

    # -- the state view (GR #1260, the SQL-view form) --------
    # The standing state the page consumes is computed at the
    # journal, as the signal_state view (stateview.py): one
    # query returning the state whole at the journal's head,
    # so the endpoint's first call stands the page complete.
    # The schema is versioned with the package and applied at
    # open (apply_state_schema, called from __init__).
    #
    # The state reads run on their own connections, never
    # the journal's (GR #1300): a state computation at the
    # live journal's scale runs for seconds, and on the
    # shared connection under the journal lock it held every
    # other path — /health, /feed, appends — silent behind
    # it. A fresh connection per read stages its own staged
    # derivations (the stage is session state) and answers
    # independently; the lock keeps only the append path
    # and the plain reads, whose statements are short.

    def _state_connection(self):
        """A fresh connection for one state read (GR #1300),
        autocommitting: the read is one statement, and the
        staged derivations it stands up are its own session's,
        dropped with the connection."""
        psycopg = _driver()
        return psycopg.connect(self._dsn, autocommit=True)

    def state_record(self, now: float) -> tuple[int, dict]:
        """The standing state at the journal's head, computed
        by the view's own function in one statement — the head
        and the record it stands at, one snapshot — read to
        the serve's moment (``now``, the publisher's clock,
        the same clock the fold reads to). The signal_state
        view states the same record at the database's own
        moment for a direct reader."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT h.latest, signal_record(h.latest, %s, %s, "
                + _SAMPLES_JSON_SQL + ") "
                "FROM (SELECT max(seq) AS latest FROM events) h",
                (now - 86400.0, now, now - 86400.0 - 3600.0),
            ).fetchone()
        if row is None or row[0] is None:
            return 0, {}
        return int(row[0]), row[1] or {}

    def state_subjects(self, max_seq: int, since: float) -> dict:
        """The subjects standing at a cursor sequence over
        the window from ``since`` — the patch's other side."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT signal_subjects(%s, %s)", (max_seq, since)
            ).fetchone()
        return row[0] or {}

    def state_window_first_seq(self, since: float) -> int | None:
        """The oldest sequence inside the window from
        ``since`` — the patch's reset test reads it."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT min(seq) FROM events WHERE occurred_at >= %s",
                (since,),
            ).fetchone()
        return int(row[0]) if row and row[0] is not None else None

    def state_long_series(self, max_seq: int, since: float,
                          now: float, floor: float) -> dict:
        """The expansion's series: the standing window as
        computed points, the viewer samples read from the
        journal's own table."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT signal_long_series(%s, %s, %s, "
                + _SAMPLES_JSON_SQL + ")",
                (max_seq, since, now, floor),
            ).fetchone()
        return row[0] or {}

    def state_counts_at(self, max_seq: int, since: float, at: float,
                        floor: float) -> dict:
        """The scrub's exact read: the counts as they stood
        at one moment."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT signal_counts_at(%s, %s, %s, "
                + _SAMPLES_JSON_SQL + ")",
                (max_seq, since, at, floor),
            ).fetchone()
        return row[0] or {}

    def note_viewer_sample(self, at: float, viewers: int,
                           floor: float) -> None:
        """Note one read's viewer count in the journal, and
        prune the samples older than the floor — the list
        prune of the publisher's memory form, at the table."""
        with self._lock:
            self._db.execute(
                "INSERT INTO viewer_samples (at, viewers) VALUES (%s, %s)",
                (at, viewers),
            )
            self._db.execute(
                "DELETE FROM viewer_samples WHERE at < %s", (floor,)
            )
            self._db.commit()

    def state_samples(self, floor: float) -> list:
        """The standing viewer samples from the floor, in
        the order they were noted."""
        with self._state_connection() as db:
            rows = db.execute(
                "SELECT at, viewers FROM viewer_samples "
                "WHERE at >= %s ORDER BY id",
                (floor,),
            ).fetchall()
        return [(float(at), int(viewers)) for at, viewers in rows]

    def subscribe(self, timeout: float | None = None):
        """The push path: yield one ``AppendNotice`` per appended
        row, as its transaction commits. The subscription holds
        its own connection (a listening connection does no other
        work) and ends when the generator is closed, or — with a
        ``timeout`` — after that many quiet seconds. Under SQLite
        the corresponding consumer polls ``tail``."""
        psycopg = _driver()
        conn = psycopg.connect(self._dsn, autocommit=True)
        try:
            conn.execute(
                psycopg.sql.SQL("LISTEN {}").format(
                    psycopg.sql.Identifier(NOTIFY_CHANNEL)
                )
            )
            for notify in conn.notifies(timeout=timeout):
                try:
                    data = json.loads(notify.payload)
                    yield AppendNotice(
                        seq=int(data["seq"]),
                        event_id=str(data["event_id"]),
                        type=str(data["type"]),
                    )
                except (ValueError, KeyError, TypeError):
                    continue  # not this store's payload shape; not ours to read
        finally:
            conn.close()

    def close(self) -> None:
        with self._lock:
            self._db.close()
```
