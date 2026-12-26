from __future__ import annotations
from ..envelope import Event, format_ts, make_event
from ..questions import QuestionManager
from .vocabulary import DEFAULT_FLAG_RECEIVER, ListSink, ORCHESTRATOR, Signal
from .claims import RouterClaims
from .pulls import RouterPulls
from .gpu import RouterGpu
from .dispatch import RouterDispatch
from .tick import RouterTick


class Router(RouterClaims, RouterPulls, RouterGpu, RouterDispatch, RouterTick):
    def __init__(
        self,
        journal,
        *,
        github=None,
        queue=None,
        gates=None,
        repos: list[str] | None = None,
        sink: ListSink | None = None,
        staging_provider=None,
        flag_receiver: str = DEFAULT_FLAG_RECEIVER,
        principal_logins: tuple[str, ...] = (),
        store=None,
    ):
        self.journal = journal
        self.github = github
        # The typed store (GR #1565): where one stands bound,
        # the router's claim movements write through to the
        # claims table in the act, so the matching state the
        # router keeps is the store's — and any reader's
        # routing question is a query over that table
        # (route_query below), not a second fold.
        self.store = store
        self.queue = queue
        self.gates = gates
        self.repos = repos or []
        self.sink = sink or ListSink()
        self.staging_provider = staging_provider or (lambda: [])
        self.flag_receiver = flag_receiver
        self.principal_logins = principal_logins
        self.questions = QuestionManager()
        self._cursor = 0
        self._seen: set[str] = set()
        self._claims: dict[tuple[str, int], dict] = {}
        self._issue_movement: dict[tuple[str, int], float] = {}
        self._green_since: dict[tuple[str, int], float] = {}
        self._green_signaled: set[tuple[str, int]] = set()
        self._flag_age_signaled: dict[str, set[float]] = {}
        self._watermarks: dict[str, float] = {}
        self._stale_signaled: set[str] = set()
        self._dead_signaled: set[int] = set()
        self._stall_stage: dict[tuple[str, int], int] = {}
        self._gpu_finish_at: float | None = None
        self._gpu_idle_signaled = False
        self._journal_events: list[tuple[int, Event]] = []

    # ------------------------------------------------------------
    # Intake and processing
    # ------------------------------------------------------------

    def note_adapter_poll(self, name: str, now: float) -> None:
        self._watermarks[name] = now
        self._stale_signaled.discard(name)

    def process_available(self, now: float) -> list[Signal]:
        """Handle every journal event past the cursor, in order."""
        before = len(self.sink.signals)
        # The read's shape is the journal interface's (events
        # and dead letters, in seq order) — the interface's
        # result types stand archived with its stores
        # (GR #2037); the router programs against the shape.
        read = self.journal.read(from_seq=self._cursor + 1)
        for seq, raw in read.dead_letters:
            if seq > self._cursor:
                self._cursor = seq
            if seq not in self._dead_signaled:
                self._dead_signaled.add(seq)
                self._emit("unhealthy", ORCHESTRATOR,
                           f"Journal row {seq} is unreadable and was dead-lettered: {raw} "
                           f"(as of {format_ts(now)})",
                           {}, "journal.dead_letter", now, now)
        for seq, event in read.events:
            self._cursor = seq
            self._journal_events.append((seq, event))
            if event.dedupe_key in self._seen:
                continue  # both intake paths saw it; it fires once
            self._seen.add(event.dedupe_key)
            self._handle(event, now)
        return self.sink.signals[before:]

    def _emit(self, kind, receiver, summary, refs, event_type, occurred_at, now, packet=None) -> Signal:
        signal = Signal(kind=kind, receiver=receiver, summary=summary, refs=refs,
                        event_type=event_type, occurred_at=occurred_at, signaled_at=now, packet=packet)
        self.sink.emit(signal)
        return signal

    # ------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------

    def _handle(self, event: Event, now: float) -> None:
        handler = getattr(self, f"_on_{event.type.replace('.', '_')}", None)
        if handler is not None:
            handler(event, now)
        if event.repo:
            raw_issue = event.refs.get("issue")
            # Two refs dialects share the key: GitHub events carry
            # the issue NUMBER; queue events carry the cross-repo
            # ref string ("DepthDriver#639"). Only the number keys
            # this board's movement map.
            if isinstance(raw_issue, int) or (isinstance(raw_issue, str) and raw_issue.isdigit()):
                key = (event.repo, int(raw_issue))
                self._issue_movement[key] = max(self._issue_movement.get(key, 0.0), event.occurred_at)

    def _live_issue(self, repo: str, number: int):
        return self.github.issue(repo, number) if self.github is not None else None

    def _live_pr(self, repo: str, number: int):
        return self.github.pr(repo, number) if self.github is not None else None


    # ------------------------------------------------------------
    # GPU queue movement (the adapter of record's vocabulary:
    # gpu.job_* and the two tenant conditions, queue_adapter/)
    # ------------------------------------------------------------


    # ------------------------------------------------------------
    # The duplicate guard and gate check (§3.8)
    # ------------------------------------------------------------


    # ------------------------------------------------------------
    # Timers
    # ------------------------------------------------------------
