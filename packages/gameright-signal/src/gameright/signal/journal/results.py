from __future__ import annotations
import hashlib
import json
import threading
import time
from dataclasses import dataclass, field
from ..envelope import Event, UnknownSchema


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
    not do.

    A store that supervises its own connection (the Postgres
    backend, GR #1535) also states that connection's standing:
    ``store_state`` — ``ok``, ``recovering`` or ``lost`` — and
    ``store_detail``, the state's own account (the recovery
    bound, the outage's elapsed span). The local stores hold
    no connection that can be lost in this sense; their state
    stands ``ok``."""

    events: int
    chain_ok: bool
    chain_verified_through: int
    chain_verified_at: float
    chain_first_bad_seq: int | None = None
    chain_detail: str = ""
    store_state: str = "ok"
    store_detail: str = ""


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
