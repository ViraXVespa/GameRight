"""Consumption (GR #1768): the standing consumers
re-homed onto the settled SQL design's native shape —
wake-and-reread.

The design of record is the Author's locked draft of
2026-12-22 (GR #1760's working paper). Its consumption
form is the one the Surface Realizer's shape already
proved in the journal layer (GR #1725, as the design
records: the form "survives nearly whole in this
shape"): a consumer LISTENs on the design's channels;
a notice wakes it; it re-reads current state through
the read layer's views and acts. What the journal
layer carried as machinery — the seq cursor, the delta
read, the poll standing behind the push — has no
successor here, because the need it answered does not
stand in this layer: the notice is stated with
the row it names (the write side, GR #1765), the state
it names stands current in the tables, and a consumer
that slept through a burst re-reads the standing state
the burst left, not a replay of it. There is no
cursor to keep and no interval to poll on: silence
wakes nothing, and a consumer with nothing pending
does nothing.

**GR #1757's intent lands here.** The Realizer's
standing form in this layer is the wake form by
construction: no consumer's form is organized around a
backend bound, no pushless-journal refusal stands
anywhere in this layer, and no polled cycle stands as
any consumer's default posture — the layer is the
PostgreSQL system's, and the wake is simply what its
consumers do. GR #1757 closes on this build's landing
with the tie on its face; the journal layer's Realizer
stands as the old layer's code until the cutover
retires it, its refusal the old layer's own.

The three standing consumers, re-homed — each
disposition from GR #1725's record re-stated against
this build (the full record stands on GR #1768's
face):

- **The board router — re-homed as
  :class:`BoardRouter`.** Its question — who a board
  event reaches — is a query over the domain tables:
  the holder join reads the issue row's claim columns
  through the read layer's standing views, the owning
  desk reads from the assignments table's relations
  (the table that dictates them), and a delivery is a
  row in the outbox (``deliveries`` — the schema's one
  event-shaped table, written here in the consumer's
  own transaction). The classes carried are the ones
  this layer's state can state: a claim movement
  reaches the holder's desk on a take and the owning
  desk on a release; an issue standing closed routes
  its prerequisite delivery to each dependent the
  closing frees; a pull request's standing reaches its
  worker's desk on a merge and the owning desk
  otherwise. The landed derivation's two disciplines
  stand carried whole: the default (an unheld issue's
  event is addressed to the owning desk and reads as
  defaulted in its own refs — ``routed: no-holder``,
  the join ``no-holder-fallback`` — never
  indistinguishable from a held delivery) and the
  refusal (a derivation yielding an empty desk refuses
  by name and writes no row; an empty recipient is a
  defect in the pass, not a delivery). Dedupe is the
  outbox's standing read: a re-route of the same
  movement finds its row standing undelivered, keyed
  on the movement's own key in the row's refs, and
  writes no second row. Two of the landed table's
  clauses change their carrier, named here rather than
  dropped silently: a comment is not state in this
  layer and derives no routing (the write side's
  stated form), and a merge's orchestrator copy has no
  row to derive from — a desk that wants merge
  deliveries states a wiring condition, which is this
  design's answer to addressed standing interest.
- **The reconciler — re-homed as
  :class:`DomainReconciler`.** What reconciliation
  remains when relations and state arrive as signals is
  the divergences no signal announces: the cross-row
  standings the schema's own constraints cannot state.
  The successor's set is closed and named — a claim
  held by a worker who stands finished (the write
  side's finish clears its claims in its own act since
  GR #1823; this branch stands as the guard for a
  finish that never lands on that path at all), a Job
  standing open under a finished worker, a worktree
  entry standing taken whose Job stands finished, a
  resource entry standing started under a finished
  worker. A wake on the
  domain channel runs one pass over the four classes'
  standing state; each correction is a state write in
  the pass's own transaction, its notice fired inside
  it (the internal writer's form — the pass is one of
  the design's contained internal writers), and the
  pass's result names every correction with its
  ground. Each correction also persists as standing
  state in the same transaction (GR #1822's noticing:
  ``reconciler_corrections``, carried by the read
  layer beside the conditions the branches picture),
  so the reconciler's activity stands readable on the
  record rather than living only in a pass's result. A pass finding nothing writes nothing and
  fires nothing. Its per-issue polling half — the
  whole-pool replay against GitHub that learned what
  the relation events now deliver as signals — dies
  with the subscription gap's cure: this module holds
  no GitHub reader at all, and no consumer in this
  layer polls a relation or a state the ingress
  delivers as a signal.
- **The wiring consumer — retired as a central
  consumer; its act re-homed as
  :class:`WiringConsumer`.** Its act — watching for the
  events a stated due condition names, and firing when
  one lands — is consumption of state changes to
  trigger work, which under the flow law is a woken
  consumer's act, and its condition evaluation over
  standing state is a read-layer read. In this layer
  the conditions stand as data: a ``triggers`` row
  whose config names a watch (a standing view's row,
  by its natural key, and a field's expected standing)
  and a delivery (the desk, kind, and summary the
  firing announces in the outbox). A wake re-reads each
  standing condition against the read layer's views;
  where a condition stands met and unfired for that
  standing, the consumer fires — the outbox row and
  the trigger's success stamp in one transaction, the
  fired standing recorded on the trigger's own config
  so the same standing never fires twice. A firing
  that fails is a ``trigger_fires`` row carrying its
  error (failures are rows; the receipts rule as table
  shape), the success stamp left unwritten so a later
  wake retries. Its firing scope stands adopted whole
  (GR #1498): a pass that matched nothing records
  nothing.

- **The seat-refill loop — built as
  :class:`RefillConsumer` (GR #1826).** The loop the
  three above left open: the assignment act stood, the
  finishes stood as writes, the notice stood as the
  wake — and no consumer closed the path from a finish
  to a refill, so every refill stood prod-driven. The
  Author's test question names the behaviour: at full
  capacity, a worker exits and its seat refills without
  a human prod. The consumer wakes on the domain
  channel; a notice naming a workers row that stands
  finished is a freed seat, and the cycle draws the
  next prepared grouping for the freed seat's desk —
  the root of the finished worker's parentage chain —
  and for the line its finish closed (the door and the
  resource gate standing on the Job the finish closed,
  as they stood). The draw is the Author's settlement
  (2026-12-22: triage's product is prepared grouping
  assignments, and autoassignment assigns from them):
  the grouping is authored once on the board — an
  umbrella issue whose sub-issues are its members —
  and the layer derives its grouping view from that
  record in the chain's standing one-way form
  (``standing_groupings`` in the read layer;
  ``domainassign.staged_grouping`` reads the same
  derivation for the draw). One source of truth, per
  her ruling: no grouping is authored in this layer,
  and no loose card is drawn — a card standing outside
  every grouping is not the draw's to take. The
  grouping's readiness is read off its own record: an
  umbrella carrying triage's unready naming stands
  unready, and the refill names it and fills nothing
  past it — unreadiness is triage's unfinished work,
  never the refill's discovery. A waiting seat is a
  worker under the desk standing open, holding no open
  Job and no claim, seated in standing order, one
  refill per freed seat. The draw runs in the cycle's
  own transaction, under a savepoint, through its
  in-transaction form
  (``domainassign.assign_grouping_in``): the grouping
  is taken whole — every member standing open claimed,
  a tree per member, the line's gate taken once, a Job
  per member — and the seating and its outcome stand
  or fall together, a failed leg rolling the whole
  take back while the outcome still lands. The outcome
  stands as a delivery in the outbox, addressed to the
  desk — ``seat.refilled`` naming the seated worker,
  the grouping, its members, their Jobs, and their
  trees, or ``seat.unfilled`` naming the reason: no
  seat waiting, no grouping standing for the desk, the
  head grouping standing unready on its record, the
  reserve held, or the draw's own leg (the desk's
  holds at the cap; a member standing blocked or
  otherwise unclaimable in its own right; a member's
  preparation incomplete — the member named, and
  nothing filled past the grouping; no gate entry
  standing; a concurrent take). The reserve is the
  cap's last seat: the loop refills while the desk's
  holds after the refill would stand at or below
  cap − 1, and the refill that would take the last
  seat proceeds only when the grouping stands priority
  (the board's priority vocabulary standing on the
  umbrella or any member) — where no cap stands on the
  admitting entry, no reserve stands either. The
  relay's parked state composes by its standing form
  (GR #1821): a worker carrying ``direction_relay_id``
  stands parked (``direction_requested`` in the read
  layer) — a closing worker carrying the flag triggers
  no refill, its outcome standing named as held for
  the wait, and a parked worker is never a refill
  candidate. The outcome's refs carry the movement's
  key (the freed worker and its finish's version), and
  a re-wake of the same finish dedupes against the
  standing row, delivered or not — the act it records
  happened once. An unfilled outcome is also the
  wake surface's fourth class (GR #1855): its wake
  row lands in the outcome's own transaction and
  its notice fires on the wake channel, so the
  exception reaches the orchestrator in the chain's
  own form — the loop's record, announced, with no
  second detector standing beside the loop. The
  cycle's end is also where the wake surface's
  discharge class is consumed (GR #1890): a
  ``grouping-discharged`` wake (domainwake) names a
  grouping its desk's draw can now reach, and the
  draw's occasion is the read the wake disposes
  against — acted where this cycle seated the
  grouping, no-act with the grouping's standing in
  plain words where the cycle answered its desk
  without seating it, and left standing where the
  cycle held no occasion at its desk at all. The loop
  also carries the shadow mode (GR #1187, slice S1
  under GR #1925; the machinery is
  :mod:`domainshadow`): at every finish it answers,
  where a waiting seat stands for the draw, it first
  computes the standing experiment's would-be seating
  — the draw's own acts under a savepoint it always
  rolls back — and lands the computation in the
  assignment record, dispatching nothing; the
  cycle's own outcome then grades that computation
  in the same transaction, and a seating grades
  every older ungraded computation of the desk
  standing against it. The experiment standing is
  the standing draw itself, the control the design
  record names; the loop's seating is untouched by
  the computation, and the record is the only trace
  it leaves. A finish with no recipient — a worker
  no desk's relation names, a desk root's own close —
  writes no row and stands named in the cycle's
  result, under the router's refusal discipline. The
  loop is notice-driven, as every consumer here
  stands: a finish whose notice no listener stood for
  leaves its seat to the desk's hand, the build's
  bound stated rather than discovered. The trigger
  fires on every finish, at capacity or below —
  capacity is where its absence was felt, not a
  condition of its firing.

The consumers' reads are the read layer's standing
views and the domain tables they compose — never a
journal, never a projection, never an outbound query.
A notice whose payload cannot be read in the
stated form is a dead letter: named in the
cycle's result, never silently skipped, and the wake
passes it (the anti-flattery rule the reconciler's
disposition carried into the Realizer: verdicts fire
on records, not on prose).

What stands here is the consumers and their proofs
only: no live consumer is swapped and no live database
is touched — standing the deployment's processes over
onto these forms, and standing the old layer's
consumers down, is the cutover's act (GR #1769), as is
the live subscription widening. GR #1730 stages from
here: its ingress route builds on the write side and
this consumption form, and its card carries the tie.
The draft's four open questions stand open; this build
settles none of them.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from . import (claiming, domainassign, domainorder,
               domainshadow, domainwake)
from .domainwrite import DOMAIN_CHANNEL, domain_payload

#: The design's channels the consumers stand on: the
#: state-change channel and the claims channel, as the
#: write side fires them.
DOMAIN = DOMAIN_CHANNEL
CLAIMS = claiming.CLAIMS_CHANNEL


class BoardRouteRefused(Exception):
    """A recipient derivation yielded an empty desk: the
    movement is named, the join that produced it is
    named, and no delivery is written. An empty
    recipient is a defect in the pass, never a delivery
    (GR #1598, carried into this layer whole)."""


@dataclass
class Notice:
    """One notice as it landed: its channel and its
    payload read in the stated form — a key naming
    a table and a row, or a claim movement naming its
    issue, worker, and action."""

    channel: str
    payload: dict


@dataclass
class DeadLetter:
    """A notice that could not be read in the
    stated form: its channel, its raw payload, and
    the ground it failed on. Named in the cycle's
    result, never silently skipped."""

    channel: str
    raw: str
    ground: str


class NoticeListener:
    """The wake's standing form: a listener on the
    design's channels, gathering the notices a burst
    leaves standing into one pending set.

    The listener owns its connection and stands it in
    autocommit — listening lives outside transactions,
    as the read layer's refresher stands. The acting
    connection is the consumer's own, separate: a cycle
    is one transaction over the acting connection, and
    the listener's connection never carries it."""

    def __init__(self, db, channels):
        db.autocommit = True
        self.db = db
        self.channels = tuple(channels)
        self._pending: list = []

    def listen(self) -> None:
        """Stand the listener on its channels."""
        for channel in self.channels:
            self.db.execute(f"LISTEN {channel}")

    def poll(self, timeout: float = 0.0) -> list:
        """Collect the notices standing on the channels,
        waiting up to ``timeout`` seconds for the first:
        the readable ones join the pending set, the
        unreadable ones stand as dead letters, and both
        stand returned as they gathered."""
        gathered = []
        for notice in self.db.notifies(timeout=timeout):
            try:
                payload = json.loads(notice.payload)
                if not isinstance(payload, dict):
                    raise ValueError("the payload is not an object")
            except (ValueError, TypeError) as exc:
                item = DeadLetter(
                    notice.channel, str(notice.payload), str(exc))
                gathered.append(item)
                self._pending.append(item)
                continue
            item = Notice(notice.channel, payload)
            gathered.append(item)
            self._pending.append(item)
        return gathered

    @property
    def pending(self) -> list:
        """The notices standing unacted."""
        return list(self._pending)

    def take_pending(self) -> list:
        """Take the standing notices whole: the cycle
        acts on exactly the ground the wake gathered."""
        taken, self._pending = self._pending, []
        return taken


class WakeReread:
    """One consumer's cycle discipline, shared: poll
    for the wake, and run one cycle over exactly the
    notices standing pending — or nothing, when silence
    stands. A consumer with nothing pending does
    nothing: no read, no write, no record."""

    CHANNELS: tuple = ()

    def __init__(self, listener_db, db):
        self.listener = NoticeListener(listener_db, self.CHANNELS)
        self.db = db

    def listen(self) -> None:
        self.listener.listen()

    def poll(self, timeout: float = 0.0) -> list:
        return self.listener.poll(timeout=timeout)

    def run_pending(self):
        """Run one cycle over the standing notices, if
        any stand: the cycle's result, or None when no
        notice has landed since the last cycle. The
        cycle is handed the wake's readable notices and
        its dead letters apart, so each result names the
        letters it passed."""
        if not self.listener.pending:
            return None
        items = self.listener.take_pending()
        notices = [n for n in items if isinstance(n, Notice)]
        dead = [n for n in items if isinstance(n, DeadLetter)]
        return self._act(notices, dead)

    def _act(self, notices, dead):  # pragma: no cover - the form
        raise NotImplementedError

    # -- the acting connection's discipline --

    def _transact(self, body):
        try:
            result = body()
            self.db.commit()
            return result
        except Exception:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the
                # record
            raise

    def _rows(self, sql, params=()):
        from psycopg.rows import dict_row

        with self.db.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    def _row(self, sql, params=()):
        rows = self._rows(sql, params)
        return rows[0] if rows else None


# ----------------------------------------------------------------
# The board router, re-homed.


@dataclass
class RouteResult:
    """One router cycle's record: the deliveries
    written (their outbox ids), the movements deduped
    against a standing row, the notices that routed
    nothing, the refusals (each named, no row written),
    and the wake's dead letters."""

    routed: list = field(default_factory=list)
    deduped: int = 0
    no_row: int = 0
    refusals: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


class BoardRouter(WakeReread):
    """The board router in the domain layer: who a
    board event reaches, answered as queries over the
    domain tables at the wake, with a delivery standing
    as a row in the outbox.

    The router wakes on both channels. A claim movement
    routes on its own notice; an issue or pull-request
    state change routes on the domain notice naming its
    row, re-read as the standing the change left. A
    notice naming a table this layer routes nothing for
    is counted, not delivered — journaled-only by
    design, in the landed table's words."""

    CHANNELS = (DOMAIN, CLAIMS)

    # -- the derivation's reads --

    def _owning_desk(self, repository_id):
        """The desk that owns a repository, from the
        assignments table's relations: the entry naming
        the repository first, an unbound entry next; the
        root's name as the relations view states it.
        None where no relation names the repo or stands
        unbound — the caller's refusal ground."""
        row = self._row(
            """
            SELECT root_name FROM standing_relations
            WHERE repository_id = %s OR repository_id IS NULL
            ORDER BY (repository_id IS NULL), id LIMIT 1
            """,
            (repository_id,),
        )
        return row["root_name"] if row else None

    def _holder(self, issue_row):
        """The holder join for one standing issue row:
        (desk, agent) where a claim stands — the
        holder's desk read off the workers composition —
        or (owning desk, None) by the default."""
        if issue_row["claimed_by"] is not None:
            worker = self._row(
                "SELECT name, desk_name FROM standing_workers"
                " WHERE id = %s",
                (issue_row["claimed_by"],),
            )
            if worker is not None:
                return worker["desk_name"], worker["name"]
        return self._owning_desk(issue_row["repository_id"]), None

    def _issue_row(self, issue_id):
        return self._row(
            "SELECT * FROM standing_issues WHERE id = %s", (issue_id,))

    def _issue_by_ref(self, repo, number):
        owner, _, name = repo.partition("/")
        return self._row(
            "SELECT * FROM standing_issues WHERE repo_owner = %s"
            " AND repo_name = %s AND number = %s",
            (owner, name, number),
        )

    def _version(self, table, row_id):
        row = self._row(
            f"SELECT lower(sys_period) AS version FROM {table}"
            " WHERE id = %s",
            (row_id,),
        )
        return str(row["version"]) if row else ""

    # -- the outbox write --

    def _deliver(self, result, desk, kind, summary, refs):
        """Write one planned delivery as an outbox row,
        deduped against the standing undelivered row for
        the same movement. An empty desk refuses by
        name before any row is written."""
        if not str(desk or "").strip():
            raise BoardRouteRefused(
                f"the recipient derivation for {kind} on "
                f"{refs.get('issue_ref') or refs.get('pr_ref') or 'a board event'} "
                f"yielded an empty desk (join: "
                f"{refs.get('join') or 'unnamed'}) — an empty "
                f"recipient is a defect in the pass, not a "
                f"delivery; no row is written")
        standing = self._row(
            "SELECT id FROM deliveries WHERE desk = %s AND kind = %s"
            " AND delivered_at IS NULL AND refs->>'source_key' = %s",
            (desk, kind, refs.get("source_key", "")),
        )
        if standing is not None:
            result.deduped += 1
            return
        row = self._row(
            "INSERT INTO deliveries (desk, kind, summary, refs)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (desk, kind, summary, json.dumps(refs, sort_keys=True)),
        )
        result.routed.append(int(row["id"]))

    # -- the classes --

    def _route_claim(self, result, notice):
        payload = notice.payload
        repo = str(payload.get("repo") or "")
        number = int(payload.get("number") or 0)
        worker = str(payload.get("worker") or "")
        action = str(payload.get("action") or "")
        at = payload.get("at")
        issue = self._issue_by_ref(repo, number)
        if issue is None:
            result.no_row += 1
            return
        short = repo.rsplit("/", 1)[-1]
        ref = f"{short}#{number}"
        source = f"claims:{ref}:{action}:{worker}:{at}"
        if action == "taken":
            desk, agent = self._holder(issue)
            refs = {"issue_ref": ref, "agent": agent or worker,
                    "join": "claims-derivation",
                    "source_key": source}
            self._deliver(
                result, desk, "board.claim",
                f"{ref}: claimed by {worker}", refs)
        elif action == "released":
            desk = self._owning_desk(issue["repository_id"])
            refs = {"issue_ref": ref, "agent": worker,
                    "routed": "no-holder",
                    "join": "no-holder-fallback",
                    "source_key": source}
            self._deliver(
                result, desk, "board.claim",
                f"{ref}: released by {worker}", refs)
        else:
            result.no_row += 1

    def _route_issue(self, result, notice):
        issue_id = int(notice.payload.get("id") or 0)
        issue = self._issue_row(issue_id)
        if issue is None:
            result.no_row += 1
            return
        if issue["state"] != "closed":
            # A state change that closes nothing routes
            # nothing in this layer's table: the issue's
            # movements reach their chairs through the
            # claim channel and the prerequisite class.
            result.no_row += 1
            return
        repo = f"{issue['repo_owner']}/{issue['repo_name']}"
        short = issue["repo_name"]
        closed_ref = f"{short}#{issue['number']}"
        version = self._version("issues", issue_id)
        dependents = self._rows(
            "SELECT * FROM standing_issues WHERE blocked_by = %s"
            " ORDER BY id",
            (issue_id,),
        )
        for dep in dependents:
            dep_ref = f"{short}#{dep['number']}"
            desk, agent = self._holder(dep)
            refs = {"issue_ref": dep_ref,
                    "prerequisite": closed_ref,
                    "source_key":
                        f"issues:{issue_id}:closed:{version}:{dep['id']}"}
            if agent is not None:
                refs["agent"] = agent
                refs["join"] = "claims-derivation"
            else:
                refs["routed"] = "no-holder"
                refs["join"] = "no-holder-fallback"
            self._deliver(
                result, desk, "board.prerequisite",
                f"{dep_ref}: its wait on {closed_ref} ended — "
                f"the prerequisite closed", refs)
        if not dependents:
            result.no_row += 1

    def _route_pull_request(self, result, notice):
        pr_id = int(notice.payload.get("id") or 0)
        pr = self._row(
            "SELECT * FROM standing_pull_requests WHERE id = %s",
            (pr_id,))
        if pr is None:
            result.no_row += 1
            return
        repo = f"{pr['repo_owner']}/{pr['repo_name']}"
        ref = f"{pr['repo_name']}#{pr['number']}"
        version = self._version("pull_requests", pr_id)
        source = f"pull_requests:{pr_id}:{pr['state']}:{version}"
        if pr["state"] == "merged" and pr["worker_id"] is not None:
            worker = self._row(
                "SELECT name, desk_name FROM standing_workers"
                " WHERE id = %s",
                (pr["worker_id"],),
            )
            if worker is not None:
                self._deliver(
                    result, worker["desk_name"], "board.pr",
                    f"{ref}: merged",
                    {"pr_ref": ref, "agent": worker["name"],
                     "join": "claims-derivation",
                     "source_key": source})
                return
        desk = self._owning_desk(pr["repository_id"])
        refs = {"pr_ref": ref, "join": "owning-desk",
                "source_key": source}
        if pr["state"] == "merged":
            refs["routed"] = "no-holder"
            refs["join"] = "no-holder-fallback"
        self._deliver(
            result, desk, "board.pr",
            f"{ref}: {pr['state']}", refs)

    # -- the cycle --

    def _act(self, notices, dead):
        result = RouteResult(dead_letters=list(dead))

        def cycle():
            for notice in notices:
                try:
                    if notice.channel == CLAIMS:
                        self._route_claim(result, notice)
                    elif notice.payload.get("table") == "issues":
                        self._route_issue(result, notice)
                    elif notice.payload.get("table") == "pull_requests":
                        self._route_pull_request(result, notice)
                    else:
                        result.no_row += 1
                except BoardRouteRefused as refusal:
                    result.refusals.append(str(refusal))
            return result

        return self._transact(cycle)


# ----------------------------------------------------------------
# The reconciler, re-homed.


@dataclass
class Correction:
    """One divergence the pass corrected: its class,
    the table and row it moved, and the ground the
    correction fired on — the record the pass's verdict
    stands on."""

    kind: str
    table: str
    row_id: int
    ground: str


@dataclass
class ReconcileResult:
    """One pass's record: every correction it made,
    named with its ground, and every standing condition
    it fired, named by its key. An empty pass corrected
    nothing, wrote nothing, and fired nothing."""

    corrections: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)
    fired: list = field(default_factory=list)


class DomainReconciler(WakeReread):
    """The reconciler's successor: the divergences no
    signal announces, corrected as state writes at the
    wake.

    The pass's set is closed — four cross-row standings
    the schema's constraints cannot state. Each stands
    as a query over the domain tables and a correction
    in the pass's own transaction, its domain notice
    fired inside the transaction, delivered at commit:
    the pass is an internal writer in the design's
    contained sense, and its corrections announce
    themselves exactly as the ingress's writes do.

    The standing-conditions slice (GR #1945–#1948,
    GR #1951) extends the pass in its own form, in two
    acts. The fifth correction closes a seat's row
    from its observed end: a worker the surface member
    reads finished while its row stands open is closed
    by the pass itself — standing, Job, and claims in
    the pass's transaction, the end's species as the
    correction's ground — so no desk hand and no seat
    act stands in the finish path. And the pass fires
    the standing conditions the read layer derives
    (heavy-job-overrun, census-disagreement,
    quiet-seat-residue) to main through the wake
    fabric: one wake row per standing instance, keyed
    by the condition, its subject, and the moment the
    ground dates from, so a condition that stands
    across many passes fires once and a condition that
    clears and stands again fires again. The census
    condition's count form is evaluated here rather
    than in the view, which stands before the prepared
    panels it would count. Silence is the default: a
    pass over a house in agreement fires nothing."""

    CHANNELS = (DOMAIN,)

    def _note(self, table, row_id, key):
        self.db.execute(
            "SELECT pg_notify(%s, %s)",
            (DOMAIN, domain_payload(table, row_id, key)))

    def _record(self, result, correction):
        """One correction, recorded as it is made: the
        pass's result names it, and the standing record
        (``reconciler_corrections``) carries it — written
        here, inside the pass's own transaction, so a
        correction that stands unrecorded cannot happen
        (GR #1822's noticing: the corrections persist as
        standing state beside the conditions they
        answer)."""
        self.db.execute(
            "INSERT INTO reconciler_corrections"
            " (kind, table_name, row_id, ground)"
            " VALUES (%s, %s, %s, %s)",
            (correction.kind, correction.table,
             correction.row_id, correction.ground),
        )
        result.corrections.append(correction)

    def _stale_claims(self, result):
        rows = self._rows(
            """
            SELECT i.id, i.number, r.owner, r.name AS repo_name,
                   w.name AS worker_name
            FROM issues i
            JOIN workers w ON w.id = i.claimed_by
            JOIN repositories r ON r.id = i.repository_id
            WHERE w.standing = 'finished' AND i.claimed_by IS NOT NULL
            ORDER BY i.id
            """)
        for row in rows:
            changed = self.db.execute(
                "UPDATE issues SET claimed_by = NULL,"
                " claimed_at = NULL WHERE id = %s"
                " AND claimed_by IS NOT NULL",
                (row["id"],),
            ).rowcount
            if changed:
                self._note("issues", row["id"],
                           f"{row['owner']}/{row['repo_name']}"
                           f"#{row['number']}")
                self._record(result, Correction(
                    "stale-claim", "issues", int(row["id"]),
                    f"the holder {row['worker_name']} stands finished; "
                    f"the claim is released"))

    def _orphaned_jobs(self, result):
        rows = self._rows(
            """
            SELECT j.id, w.name AS worker_name,
                   lower(w.sys_period) AS since
            FROM work_records j
            JOIN workers w ON w.id = j.worker_id
            WHERE j.finished_at IS NULL AND w.standing = 'finished'
            ORDER BY j.id
            """)
        for row in rows:
            changed = self.db.execute(
                "UPDATE work_records SET finished_at = %s,"
                " outcome = 'reconciled', proof = %s"
                " WHERE id = %s AND finished_at IS NULL",
                (row["since"],
                 f"the worker {row['worker_name']} stands finished; "
                 f"the pass closes the Job its finish left open",
                 row["id"]),
            ).rowcount
            if changed:
                self._note("work_records", row["id"], row["worker_name"])
                self._record(result, Correction(
                    "orphaned-job", "work_records", int(row["id"]),
                    f"the worker {row['worker_name']} stands finished; "
                    f"its open Job is closed as reconciled"))

    def _stranded_worktrees(self, result):
        rows = self._rows(
            """
            SELECT q.id, q.name FROM worktree_queue q
            JOIN work_records j ON j.id = q.job_id
            WHERE q.state = 'taken' AND j.finished_at IS NOT NULL
            ORDER BY q.id
            """)
        for row in rows:
            changed = self.db.execute(
                "UPDATE worktree_queue SET state = 'spent'"
                " WHERE id = %s AND state = 'taken'",
                (row["id"],),
            ).rowcount
            if changed:
                self._note("worktree_queue", row["id"], row["name"])
                self._record(result, Correction(
                    "stranded-worktree", "worktree_queue",
                    int(row["id"]),
                    "the Job that took the entry stands finished; "
                    "the entry is retired to spent"))

    def _stranded_resources(self, result):
        rows = self._rows(
            """
            SELECT q.id, q.queue, w.name AS worker_name,
                   lower(w.sys_period) AS since
            FROM resource_queue q
            JOIN workers w ON w.id = q.worker_id
            WHERE q.state = 'started' AND w.standing = 'finished'
            ORDER BY q.id
            """)
        for row in rows:
            changed = self.db.execute(
                "UPDATE resource_queue SET state = 'failed',"
                " error = %s, finished_at = %s"
                " WHERE id = %s AND state = 'started'",
                ("the holding worker stands finished — reconciled",
                 row["since"], row["id"]),
            ).rowcount
            if changed:
                self._note("resource_queue", row["id"], row["queue"])
                self._record(result, Correction(
                    "stranded-resource", "resource_queue",
                    int(row["id"]),
                    f"the holding worker {row['worker_name']} stands "
                    f"finished; the started entry is failed as "
                    f"reconciled"))

    def _close_unclosed_ends(self, result):
        """The fifth correction (GR #1951): a seat
        whose end stands observed in the surface
        member while its row stands open is closed by
        this pass — the worker's standing, its open
        Job closed as finished at the observed end,
        and its claims released, all in the pass's own
        transaction, the observed end as the ground.
        No desk hand and no seat act stands in the
        path; an end the member has not observed is
        not this correction's to invent."""
        rows = self._rows(
            "SELECT row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = 'unclosed-end'"
            " ORDER BY row_id")
        for row in rows:
            worker_id = int(row["row_id"])
            changed = self.db.execute(
                "UPDATE workers SET standing = 'finished',"
                " current_item = NULL"
                " WHERE id = %s AND standing = 'open'",
                (worker_id,),
            ).rowcount
            if not changed:
                continue
            self._note("workers", worker_id, row["key"])
            job = self._row(
                "SELECT id FROM work_records"
                " WHERE worker_id = %s AND finished_at IS NULL"
                " ORDER BY started_at DESC LIMIT 1",
                (worker_id,))
            if job is not None:
                self.db.execute(
                    "UPDATE work_records SET finished_at = %s,"
                    " outcome = 'finished', proof = %s"
                    " WHERE id = %s",
                    (row["since"],
                     "closed by the reconciler from the"
                     " observed end (GR #1951)",
                     int(job["id"])),
                )
                self._note("work_records", int(job["id"]),
                           row["key"])
            held = self._rows(
                "SELECT i.id, i.number, r.owner, r.name"
                " AS repo_name FROM issues i"
                " JOIN repositories r"
                " ON r.id = i.repository_id"
                " WHERE i.claimed_by = %s ORDER BY i.id",
                (worker_id,))
            for issue in held:
                cleared = self.db.execute(
                    "UPDATE issues SET claimed_by = NULL,"
                    " claimed_at = NULL WHERE id = %s"
                    " AND claimed_by = %s",
                    (int(issue["id"]), worker_id),
                ).rowcount
                if cleared:
                    self._note(
                        "issues", int(issue["id"]),
                        f"{issue['owner']}/{issue['repo_name']}"
                        f"#{issue['number']}")
            self._record(result, Correction(
                "unclosed-end", "workers", worker_id,
                row["ground"]))

    #: The conditions the pass fires (GR #1945–#1947):
    #: the read layer derives them; the pass carries
    #: each standing instance to main through the wake
    #: fabric, once. GR #1948's generated-class
    #: condition stands retired by GR #1929's landing
    #: and is not among them.
    _FIRING_CONDITIONS = (
        "heavy-job-overrun",
        "census-disagreement",
        "quiet-seat-residue",
    )

    def _fire_conditions(self, result):
        rows = self._rows(
            "SELECT condition, \"table\", row_id, key,"
            " ground, since FROM standing_conditions"
            " WHERE condition IN ('heavy-job-overrun',"
            " 'census-disagreement', 'quiet-seat-residue')"
            " ORDER BY condition, row_id")
        instances = [dict(row) for row in rows]
        counts = self._row(
            "SELECT (SELECT count(*) FROM"
            " presentation_workers) AS composed,"
            " (SELECT count(*) FROM"
            " standing_current_workers) AS standing,"
            " (SELECT max(generation) FROM"
            " presentation_refreshes) AS generation,"
            " (SELECT max(refreshed_at) FROM"
            " presentation_refreshes) AS refreshed,"
            " ((SELECT max(refreshed_at) FROM"
            " presentation_refreshes) < clock_timestamp()"
            " - interval '300 seconds') AS past_bound")
        if (counts is not None and counts["past_bound"]
                and counts["composed"] != counts["standing"]):
            # The census condition's count form (GR
            # #1946), evaluated by the pass: the view
            # stands before the prepared panels in the
            # read layer's standing order, so the count
            # comparison — composed panel against the
            # standing set it prepares — is the pass's
            # to make, past the same freshness bound.
            instances.append({
                "condition": "census-disagreement",
                "table": "presentation_state",
                "row_id": int(counts["generation"] or 0),
                "key": "presentation-workers",
                "ground": (
                    f"the composed workers panel carries "
                    f"{counts['composed']} rows; the standing"
                    f" set carries {counts['standing']} — the"
                    f" composition disagrees with the"
                    f" database"),
                "since": counts["refreshed"],
            })
        for instance in instances:
            since = instance["since"]
            since_iso = (since.isoformat()
                         if since is not None else "")
            if instance["key"] == "presentation":
                # The freshness instance is the stale
                # composition itself: movements landing
                # behind it do not make it a new
                # instance, or a dead refresher under an
                # active house would fire per movement.
                instance_key = f"generation:{instance['row_id']}"
            elif instance["key"] == "presentation-workers":
                instance_key = f"generation:{instance['row_id']}"
            else:
                instance_key = since_iso
            already = self._row(
                "SELECT id FROM wake_entries"
                " WHERE kind = %s AND subject = %s"
                " AND refs ->> 'condition' = %s"
                " AND refs ->> 'instance' = %s",
                (domainwake.KIND_STANDING_CONDITION,
                 instance["key"], instance["condition"],
                 instance_key))
            if already is not None:
                continue
            worker_id = None
            if instance["table"] == "workers":
                worker_id = int(instance["row_id"])
            elif instance["table"] == "resource_queue":
                holder = self._row(
                    "SELECT worker_id FROM resource_queue"
                    " WHERE id = %s",
                    (int(instance["row_id"]),))
                if holder is not None:
                    worker_id = holder["worker_id"]
            refs = {
                "condition": instance["condition"],
                "table": instance["table"],
                "row_id": int(instance["row_id"]),
                "instance": instance_key,
                "since": since_iso,
                "ground": instance["ground"],
            }
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_STANDING_CONDITION,
                instance["key"], worker_id=worker_id,
                refs=refs)
            self.db.execute(
                "SELECT pg_notify(%s, %s)",
                (domainwake.WAKE_CHANNEL,
                 domainwake.wake_payload(
                     wake_id, instance["key"])))
            result.fired.append(instance["key"])

    def _act(self, notices, dead):
        result = ReconcileResult(dead_letters=list(dead))

        def cycle():
            self._close_unclosed_ends(result)
            self._stale_claims(result)
            self._orphaned_jobs(result)
            self._stranded_worktrees(result)
            self._stranded_resources(result)
            self._fire_conditions(result)
            return result

        return self._transact(cycle)


# ----------------------------------------------------------------
# The wiring consumer's act, re-homed.


@dataclass
class WiringResult:
    """One wiring pass's record: the conditions that
    fired (their trigger names), and the firings that
    failed (each with its error — the same error its
    trigger_fires row carries). A pass that matched
    nothing records nothing: both stand empty."""

    fired: list = field(default_factory=list)
    failures: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


#: A watch's panel: the standing view it reads, the
#: columns its natural key names, and the base table
#: whose sys_period versions the standing.
_WATCH_PANELS = {
    "issues": ("standing_issues", "issues"),
    "pull_requests": ("standing_pull_requests", "pull_requests"),
    "workers": ("standing_workers", "workers"),
}


class WiringConsumer(WakeReread):
    """The wiring consumer's act in the domain layer:
    stated due conditions over standing state, fired at
    the wake.

    A condition stands as a ``triggers`` row whose
    config carries a ``watch`` (a panel, the row's
    natural key, a field, the standing it must hold)
    and a ``deliver`` (the outbox row the firing
    announces). A trigger row carrying no watch is not
    this consumer's — the triggers table serves other
    machinery too — and stands skipped, never an error.
    """

    CHANNELS = (DOMAIN,)

    def _watched_row(self, watch):
        panel = _WATCH_PANELS.get(str(watch.get("panel") or ""))
        if panel is None:
            raise ValueError(
                f"the watch names no standing panel: "
                f"{watch.get('panel')!r} — the panels are "
                + ", ".join(sorted(_WATCH_PANELS)))
        view, table = panel
        if "name" in watch:
            row = self._row(
                f"SELECT * FROM {view} WHERE name = %s",
                (str(watch["name"]),))
        else:
            owner, _, name = str(watch.get("repo") or "").partition("/")
            row = self._row(
                f"SELECT * FROM {view} WHERE repo_owner = %s"
                " AND repo_name = %s AND number = %s",
                (owner, name, int(watch.get("number") or 0)))
        if row is None:
            return None, table
        version = self._row(
            f"SELECT lower(sys_period) AS version FROM {table}"
            " WHERE id = %s",
            (row["id"],),
        )
        return (row, str(version["version"]) if version else ""), table

    def _fire(self, result, trigger, row, version):
        config = trigger["config"] or {}
        deliver = config.get("deliver") or {}
        desk = str(deliver.get("desk") or "")
        name = trigger["name"]
        if not desk.strip():
            raise BoardRouteRefused(
                f"the wiring condition {name!r} names an empty "
                f"desk — an empty recipient is a defect in the "
                f"pass, not a delivery; no row is written")
        refs = {"trigger": name,
                "watch": config.get("watch") or {},
                "version": version,
                "source_key": f"wiring:{name}:{version}"}
        row_id = self._row(
            "INSERT INTO deliveries (desk, kind, summary, refs)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (desk, str(deliver.get("kind") or "wiring.fired"),
             str(deliver.get("summary") or ""), json.dumps(refs, sort_keys=True)),
        )
        fired_config = dict(config)
        fired_config["fired"] = {"version": version}
        self.db.execute(
            "UPDATE triggers SET last_success_at = clock_timestamp(),"
            " config = %s WHERE id = %s",
            (json.dumps(fired_config, sort_keys=True), trigger["id"]),
        )
        result.fired.append(name)
        return int(row_id["id"])

    def _evaluate(self, result, trigger):
        config = trigger["config"] or {}
        watch = config.get("watch")
        if not watch:
            return  # not this consumer's row; it stands
            # skipped, never an error
        found, _table = self._watched_row(watch)
        if found is None:
            return  # the watched row does not stand;
            # the condition cannot stand met
        row, version = found
        field = str(watch.get("field") or "")
        if row.get(field) != watch.get("equals"):
            return  # the standing is not the watched one
        fired = (config.get("fired") or {}).get("version")
        if fired == version:
            return  # this standing already fired; a
            # standing fires once
        try:
            self.db.execute("SAVEPOINT wiring_fire")
            self._fire(result, trigger, row, version)
            self.db.execute("RELEASE SAVEPOINT wiring_fire")
        except Exception as exc:
            self.db.execute("ROLLBACK TO SAVEPOINT wiring_fire")
            self.db.execute("RELEASE SAVEPOINT wiring_fire")
            self.db.execute(
                "INSERT INTO trigger_fires (trigger_id, error)"
                " VALUES (%s, %s)",
                (trigger["id"], str(exc)),
            )
            result.failures.append((trigger["name"], str(exc)))

    def _act(self, notices, dead):
        result = WiringResult(dead_letters=list(dead))

        def cycle():
            triggers = self._rows(
                "SELECT id, name, config FROM triggers ORDER BY id")
            for trigger in triggers:
                self._evaluate(result, trigger)
            return result

        return self._transact(cycle)


# ----------------------------------------------------------------
# The seat-refill loop (GR #1826).


@dataclass
class Refilled:
    """One freed seat the loop filled: the worker whose
    finish freed it, the seat that took the refill, the
    grouping it took whole (its umbrella's ref), the
    members it stands on, and the Jobs the draw opened
    — one per member, in the record's order."""

    freed_worker: str
    seated_worker: str
    grouping_ref: str
    member_refs: tuple
    job_ids: tuple


@dataclass
class Unfilled:
    """One freed seat the loop left standing, with the
    reason named: its code and its plain words, the
    same words its outbox row carries."""

    freed_worker: str
    reason: str
    detail: str


@dataclass
class WakeDisposition:
    """One discharge wake the cycle disposed (GR
    #1890): the wake's row, the grouping it named, and
    the disposition it ended in — acted where the
    draw seated the grouping at this occasion, no-act
    with its reason where the grouping stands."""

    wake_id: int
    grouping_ref: str
    disposition: str
    reason: str


@dataclass
class RefillResult:
    """One refill cycle's record: the seats refilled,
    the seats left standing with their named reasons,
    the finishes that earned no row (each named, under
    the refusal discipline), the re-wakes deduped
    against a standing outcome, the notices that named
    no exit, the discharge wakes the cycle disposed,
    and the wake's dead letters."""

    refilled: list = field(default_factory=list)
    unfilled: list = field(default_factory=list)
    refusals: list = field(default_factory=list)
    deduped: int = 0
    no_row: int = 0
    discharges: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


#: The board's priority vocabulary, as the issues carry
#: it: a grouping wearing either label — on its
#: umbrella or any member — stands priority work, and
#: priority work alone takes the reserve seat.
PRIORITY_LABELS = ("priority:high", "priority:critical")


class RefillConsumer(WakeReread):
    """The seat-refill loop in the domain layer
    (GR #1826): a worker's finish write wakes the loop,
    and the freed seat's refill is the grouping draw
    called for its desk, its outcome standing in the
    outbox.

    The consumer wakes on the domain channel alone. A
    notice naming a workers row that stands finished is
    the trigger; a notice naming a worker standing open
    (a start) moves nothing, and a notice naming another
    table is counted, not acted on. The cycle's
    transaction carries the whole act per finish: the
    reads that judge it, the draw itself under a
    savepoint, and the outcome row — so the seating and
    its record stand or fall together.

    The shadow mode rides the same cycle (GR #1187,
    slice S1): the experiment named by
    :data:`SHADOW_EXPERIMENT` stands computed at every
    finish the loop answers with a draw, and graded
    against the cycle's outcome in the outcome's own
    act — see :mod:`domainshadow`. Standing it down is
    the experiment's own act (the name set to None);
    the loop's seating never reads the computation.

    The house order judges the same cycle (GR #1558):
    the standing order that scopes the freed seat's
    desk, read at draw time from the board record it
    stands on — see :mod:`domainorder` — judges the
    draw's pick beside readiness and the reserve, and
    a pick it excludes stands unfilled with the order
    as its named leg. The order is a judgment among
    this consumer's own, not a draw behaviour: the
    draw and the shadow computation stand untouched
    by it."""

    CHANNELS = (DOMAIN,)

    #: The standing shadow experiment: the standing
    #: draw itself, the control GR #1187's design
    #: record names for the machinery's first landing.
    SHADOW_EXPERIMENT = domainshadow.EXPERIMENT_STANDING_DRAW

    # -- the cycle's reads --

    def _worker_row(self, worker_id):
        return self._row(
            "SELECT id, name, standing, desk_id, desk_name"
            " FROM standing_workers WHERE id = %s",
            (worker_id,))

    def _version(self, worker_id):
        row = self._row(
            "SELECT lower(sys_period) AS version FROM workers"
            " WHERE id = %s",
            (worker_id,))
        return str(row["version"]) if row else ""

    def _parked(self, worker_id):
        """The relay's parked state, by its standing
        form (GR #1821): the worker row's relay flag
        standing non-null. The flag is the state; no
        second read of the wait stands here."""
        row = self._row(
            "SELECT direction_relay_id FROM workers WHERE id = %s",
            (worker_id,))
        return row is not None and row["direction_relay_id"] is not None

    def _candidate(self, desk_id):
        """The desk's waiting seat: a worker under the
        desk standing open, holding no open Job and no
        claim, and not parked — the oldest standing
        first, the seats' standing order."""
        return self._row(
            """
            SELECT v.id, v.name FROM standing_workers v
            JOIN workers w ON w.id = v.id
            WHERE v.desk_id = %s AND v.id <> %s
              AND v.standing = 'open'
              AND w.direction_relay_id IS NULL
              AND NOT EXISTS (
                  SELECT 1 FROM work_records j
                  WHERE j.worker_id = v.id
                    AND j.finished_at IS NULL)
              AND NOT EXISTS (
                  SELECT 1 FROM issues i WHERE i.claimed_by = v.id)
            ORDER BY v.id LIMIT 1
            """,
            (desk_id, desk_id))

    def _freed_line(self, worker_id):
        """The line the freed seat stood on: the door
        and the resource gate of the Job its finish
        closed — the worker's latest finished Job —
        standing as they stood. No Job, no line: the
        refill call stands undoored and ungated."""
        job = self._row(
            "SELECT door, resource_queue_id FROM work_records"
            " WHERE worker_id = %s AND finished_at IS NOT NULL"
            " ORDER BY finished_at DESC, id DESC LIMIT 1",
            (worker_id,))
        if job is None:
            return None, None
        queue = None
        if job["resource_queue_id"] is not None:
            entry = self._row(
                "SELECT queue FROM resource_queue WHERE id = %s",
                (job["resource_queue_id"],))
            queue = entry["queue"] if entry else None
        return job["door"] or None, queue

    def _repo_name(self, repository_id):
        row = self._row(
            "SELECT owner, name FROM repositories WHERE id = %s",
            (repository_id,))
        return row["name"] if row else ""

    def _member_ref(self, repository_id, number):
        return f"{self._repo_name(repository_id)}#{number}"

    def _grouping_priority(self, grouping):
        """The grouping stands priority when the board's
        priority vocabulary stands on its record — the
        umbrella or any member carrying it, read off the
        derived labels."""
        ids = [grouping.umbrella_id]
        ids += [m.issue_id for m in grouping.members]
        rows = self._rows(
            "SELECT label FROM issue_labels"
            " WHERE issue_id = ANY(%s)",
            (ids,))
        return any(row["label"] in PRIORITY_LABELS for row in rows)

    def _member_standing(self, member):
        """The member's standing in plain words, for a
        leg that names it: closed, blocked (its blocker
        named), or held."""
        row = self._row(
            """
            SELECT m.state, m.claimed_by,
                   b.number AS blocked_number,
                   b.repository_id AS blocked_repo
            FROM issues m
            LEFT JOIN issues b ON b.id = m.blocked_by
            WHERE m.id = %s
            """,
            (member.issue_id,))
        if row is None:
            return "no longer stands in the record"
        if row["claimed_by"] is not None:
            return "stands held by a live claim"
        if row["state"] != "open":
            return f"stands {row['state']}"
        if row["blocked_number"] is not None:
            return ("stands blocked by "
                    + self._member_ref(row["blocked_repo"],
                                        row["blocked_number"]))
        return "stands open and unclaimable"

    # -- the outcome's write --

    def _record(self, result, desk, kind, summary, refs, outcome):
        self._row(
            "INSERT INTO deliveries (desk, kind, summary, refs)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (desk, kind, summary, json.dumps(refs, sort_keys=True)),
        )
        # The cycle's own account of itself, for the
        # discharge wakes' consumption at the cycle's
        # end (GR #1890): the desks this cycle answered
        # a finish for, their outcomes, and the
        # groupings it seated, by umbrella.
        desks = getattr(self, "_cycle_desks", None)
        if desks is not None:
            desks[desk] = (kind, refs)
            if kind == "seat.refilled":
                self._cycle_seated[int(refs["grouping_issue_id"])] = (
                    summary)
        if kind == "seat.unfilled":
            # The wake surface's unrefilled class (GR
            # #1855), in its composed form: the loop has
            # closed the course, so the class's rows are
            # the loop's own unfilled outcomes announced
            # to main — the wake row lands in the
            # outcome's own transaction, carrying its
            # refs and reason, deduped by the outcome's
            # own key above, and the wake notice fires
            # with it (pg_notify inside a transaction is
            # delivered at its commit, as every notice
            # in this layer is). A filled seat writes
            # no wake row.
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_SEAT_UNREFILLED, summary,
                worker_id=int(refs["freed_worker_id"]), refs=refs)
            self.db.execute(
                "SELECT pg_notify(%s, %s)",
                (domainwake.WAKE_CHANNEL,
                 domainwake.wake_payload(
                     wake_id, str(refs["freed_worker"]))))
        if kind == "seat.refilled":
            result.refilled.append(outcome)
        else:
            result.unfilled.append(outcome)
        # The shadow's grading rides the outcome's own
        # act (GR #1187, slice S1): the computation this
        # cycle made grades against this outcome, and a
        # seating grades the desk's older ungraded
        # computations standing against it — all in the
        # cycle's transaction, beside the outcome row.
        pending = getattr(self, "_shadow_pending", None)
        if pending is not None or kind == "seat.refilled":
            domainshadow.grade_cycle_outcome(
                self.db, desk=desk, kind=kind, summary=summary,
                refs=refs, own_row_id=pending)
            self._shadow_pending = None

    def _unfilled(self, result, desk, freed, source_key,
                  reason, detail, extra=None):
        refs = {"freed_worker": freed["name"],
                "freed_worker_id": int(freed["id"]),
                "reason": reason, "source_key": source_key}
        if extra:
            refs.update(extra)
        self._record(
            result, desk, "seat.unfilled", detail, refs,
            Unfilled(freed["name"], reason, detail))

    # -- one finish's refill --

    def _refill(self, result, worker_id):
        freed = self._worker_row(worker_id)
        if freed is None or freed["standing"] != "finished":
            # A start's notice, or a row the table no
            # longer holds: no exit stands to refill.
            result.no_row += 1
            return
        source_key = f"refill:{worker_id}:{self._version(worker_id)}"
        standing = self._row(
            "SELECT id FROM deliveries"
            " WHERE refs->>'source_key' = %s",
            (source_key,))
        if standing is not None:
            result.deduped += 1
            return
        desk_id = int(freed["desk_id"])
        desk = freed["desk_name"]
        # The shadow's other grading occasion (GR
        # #1187, slice S1): a seating a surface took by
        # its own call stands in work_records with no
        # cycle of the loop's to grade against — the
        # desk's ungraded computations grade against it
        # at the next finish the loop answers for the
        # desk, in this cycle's transaction.
        if self.SHADOW_EXPERIMENT is not None:
            domainshadow.grade_standing_against_record(
                self.db, desk=desk)
        relation = self._row(
            "SELECT 1 AS stands FROM assignments"
            " WHERE root_worker_id = %s LIMIT 1",
            (desk_id,))
        if relation is None:
            result.refusals.append(
                f"no desk's relation names {freed['name']}: "
                f"its root {desk} stands in no assignments "
                f"entry — no recipient stands for its "
                f"refill; no row is written")
            return
        if worker_id == desk_id:
            result.refusals.append(
                f"{freed['name']} stands as its desk's root — "
                f"a desk's own close frees no seat; no row "
                f"is written")
            return
        if self._parked(worker_id):
            self._unfilled(
                result, desk, freed, source_key, "parked",
                f"{freed['name']}'s seat stands unfilled: the "
                f"worker stands parked (direction_requested) — "
                f"its seat does not refill out from under "
                f"its wait")
            return
        seat = self._candidate(desk_id)
        if seat is None:
            self._unfilled(
                result, desk, freed, source_key, "no-seat",
                f"{freed['name']}'s seat stands unfilled: no "
                f"seat stands waiting under {desk} — an open "
                f"worker holding no Job and no claim")
            return
        door, queue = self._freed_line(worker_id)
        # The shadow computation (GR #1187, slice S1):
        # the standing experiment's would-be seating
        # for this freed seat, computed through the
        # draw's own acts under a savepoint the
        # computation always rolls back, and recorded —
        # the loop's own draw below reads the standing
        # state untouched by it, and the outcome grades
        # the computation in its own act (see _record).
        self._shadow_pending = None
        if self.SHADOW_EXPERIMENT is not None:
            self._shadow_pending = domainshadow.compute_and_record(
                self.db, experiment=self.SHADOW_EXPERIMENT,
                desk=desk, freed_worker_id=worker_id,
                seat_worker_id=int(seat["id"]),
                door=door, queue=queue)
        grouping = domainassign.staged_grouping(
            self.db, int(seat["id"]), door=door)
        if grouping is None:
            self._unfilled(
                result, desk, freed, source_key, "no-grouping",
                f"{freed['name']}'s seat stands unfilled: no "
                f"prepared grouping stands for {desk} on "
                f"triage's record — the draw takes groupings "
                f"whole, and none stands for the desk")
            return
        umbrella_ref = self._member_ref(
            grouping.umbrella_repository_id, grouping.umbrella_number)
        if not grouping.ready:
            self._unfilled(
                result, desk, freed, source_key, "grouping-unready",
                f"{freed['name']}'s seat stands unfilled: the "
                f"grouping {umbrella_ref} stands named unready "
                f"on its record at triage — its preparation is "
                f"triage's unfinished work, and the refill "
                f"fills nothing past it",
                {"grouping_ref": umbrella_ref,
                 "grouping_issue_id": grouping.umbrella_id})
            return
        order = domainorder.standing_order(self.db, desk)
        if order is not None:
            exclusion = domainorder.excluded_by(
                self.db, order, grouping)
            if exclusion is not None:
                order_ref = self._member_ref(
                    order.repository_id, order.issue_number)
                self._unfilled(
                    result, desk, freed, source_key, "order",
                    f"{freed['name']}'s seat stands unfilled: "
                    f"the grouping {umbrella_ref} stands "
                    f"outside the pool the standing order "
                    f"{order_ref} constrains seating to — "
                    f"{exclusion}; the order is the reason, "
                    f"and the seat takes nothing past it",
                    {"grouping_ref": umbrella_ref,
                     "grouping_issue_id": grouping.umbrella_id,
                     "order_ref": order_ref,
                     "order_issue_id": order.issue_id})
                return
        open_count = len(grouping.open_members)
        if (grouping.seat_cap is not None
                and grouping.holds < grouping.seat_cap
                and grouping.holds + open_count == grouping.seat_cap
                and not self._grouping_priority(grouping)):
            self._unfilled(
                result, desk, freed, source_key, "reserve",
                f"{freed['name']}'s seat stands unfilled: "
                f"{desk}'s holds stand at {grouping.holds} of "
                f"its cap {grouping.seat_cap} — the grouping "
                f"{umbrella_ref} would take the last seat, "
                f"which stands in reserve for priority work, "
                f"and the grouping does not stand priority",
                {"grouping_ref": umbrella_ref,
                 "grouping_issue_id": grouping.umbrella_id})
            return
        self.db.execute("SAVEPOINT refill_act")
        try:
            seating = domainassign.assign_grouping_in(
                self.db, int(seat["id"]), grouping,
                door=door, queue=queue)
        except domainassign.AssignmentRefusal as refusal:
            self.db.execute("ROLLBACK TO SAVEPOINT refill_act")
            self.db.execute("RELEASE SAVEPOINT refill_act")
            self._unfilled(
                result, desk, freed, source_key, "refused",
                f"{freed['name']}'s seat stands unfilled: "
                f"{refusal}")
            return
        if not seating.assignments:
            self.db.execute("ROLLBACK TO SAVEPOINT refill_act")
            self.db.execute("RELEASE SAVEPOINT refill_act")
            member = next(
                (m for m in grouping.members
                 if m.issue_id == seating.member_issue_id), None)
            member_ref = self._member_ref(
                seating.member_repository_id,
                seating.member_issue_number)
            detail = {
                domainassign.LEG_AT_CAP: (
                    f"the grouping {umbrella_ref} would carry "
                    f"{desk}'s holds past the admitting entry's "
                    f"seat cap — the draw takes no more"),
                domainassign.LEG_CONTENDED: (
                    f"the grouping {umbrella_ref}'s member "
                    f"{member_ref} stood under a concurrent "
                    f"take — the seat stands unfilled this wake"),
                domainassign.LEG_MEMBER_STANDING: (
                    f"the grouping {umbrella_ref}'s member "
                    f"{member_ref} "
                    f"{self._member_standing(member) if member else 'no longer stands claimable'}"
                    f" — the grouping seats whole or not at "
                    f"all, and the refill fills nothing past it"),
                domainassign.LEG_HEAD_UNPREPARED: (
                    f"the grouping {umbrella_ref}'s member "
                    f"{member_ref} stands claimable but no "
                    f"prepped worktree stands for its "
                    f"repository — its preparation is "
                    f"incomplete, and the refill fills nothing "
                    f"past the grouping"),
                domainassign.LEG_GATE_EMPTY: (
                    f"no entry stands queued in the {queue} "
                    f"queue for the freed seat's line — the "
                    f"seat stands unfilled"),
            }[seating.leg]
            extra = {"grouping_ref": umbrella_ref,
                     "grouping_issue_id": grouping.umbrella_id}
            if seating.member_issue_id is not None:
                extra["member_issue_id"] = seating.member_issue_id
            self._unfilled(
                result, desk, freed, source_key, seating.leg,
                f"{freed['name']}'s seat stands unfilled: {detail}",
                extra)
            return
        self.db.execute("RELEASE SAVEPOINT refill_act")
        member_refs = tuple(
            self._member_ref(got.repository_id, got.issue_number)
            for got in seating.assignments)
        job_ids = tuple(got.job_id for got in seating.assignments)
        trees = [got.worktree_name for got in seating.assignments]
        self._record(
            result, desk, "seat.refilled",
            f"{freed['name']}'s seat refilled: {seat['name']} "
            f"takes the grouping {umbrella_ref} whole — "
            f"{', '.join(member_refs)} (Jobs "
            f"{', '.join(str(j) for j in job_ids)}, trees "
            f"{', '.join(trees)})",
            {"freed_worker": freed["name"],
             "freed_worker_id": int(freed["id"]),
             "seated_worker": seat["name"],
             "seated_worker_id": int(seat["id"]),
             "grouping_ref": umbrella_ref,
             "grouping_issue_id": grouping.umbrella_id,
             "member_refs": list(member_refs),
             "job_ids": list(job_ids),
             "worktrees": trees,
             "source_key": source_key},
            Refilled(freed["name"], seat["name"], umbrella_ref,
                     member_refs, job_ids))

    # -- the cycle --

    def _act(self, notices, dead):
        result = RefillResult(dead_letters=list(dead))
        self._cycle_desks: dict = {}
        self._cycle_seated: dict = {}

        def cycle():
            for notice in notices:
                if notice.payload.get("table") != "workers":
                    result.no_row += 1
                    continue
                self._refill(result, int(notice.payload.get("id") or 0))
            self._dispose_discharge_wakes(result)
            return result

        return self._transact(cycle)

    # -- the discharge wakes' consumption (GR #1890) --

    def _grouping_desk(self, repository_id):
        """The desk a repository's groupings answer to,
        from the assignments table's relations, as the
        router reads them: the entry naming the
        repository first, an unbound entry next; None
        where no relation names the repo."""
        row = self._row(
            """
            SELECT root_name FROM standing_relations
            WHERE repository_id = %s OR repository_id IS NULL
            ORDER BY (repository_id IS NULL), id LIMIT 1
            """,
            (repository_id,),
        )
        return row["root_name"] if row else None

    def _discharge_standing(self, umbrella_id, umbrella_ref,
                            desk, outcome):
        """The grouping's standing at this read, in
        plain words — the no-act reason a discharge
        wake ends in when the draw did not seat it.
        The standing is read, not inferred: the
        grouping's own row on the board's composition,
        its members' claims and blocks, and only then
        the desk's outcome at this occasion."""
        standing = self._row(
            "SELECT ready, open_members FROM standing_groupings"
            " WHERE id = %s",
            (umbrella_id,),
        )
        if standing is None:
            return (f"the grouping {umbrella_ref} no longer stands"
                    " on the board's record — its umbrella stands"
                    " closed or memberless, and no draw can take it")
        if not standing["ready"]:
            return (f"the grouping {umbrella_ref} stands named"
                    " unready on its record at triage — the draw"
                    " fills nothing past it")
        members = self._rows(
            """
            SELECT mr.owner || '/' || mr.name AS mrepo, m.number,
                   m.state, m.claimed_by,
                   br.owner || '/' || br.name AS brepo, b.number
                   AS bnumber
            FROM issues m
            JOIN repositories mr ON mr.id = m.repository_id
            LEFT JOIN issues b ON b.id = m.blocked_by
            LEFT JOIN repositories br ON br.id = b.repository_id
            WHERE m.parent_id = %s ORDER BY m.id
            """,
            (umbrella_id,),
        )
        for member in members:
            member_ref = f"{member['mrepo']}#{member['number']}"
            if member["claimed_by"] is not None:
                return (f"the grouping {umbrella_ref}'s member"
                        f" {member_ref} stands claimed — the"
                        " grouping seats whole or not at all")
            if member["bnumber"] is not None:
                return (f"the grouping {umbrella_ref}'s member"
                        f" {member_ref} stands blocked by"
                        f" {member['brepo']}#{member['bnumber']}")
        if not standing["open_members"]:
            return (f"no member of the grouping {umbrella_ref}"
                    " stands open — its work stands done")
        kind, refs = outcome
        if kind == "seat.refilled":
            return (f"the grouping {umbrella_ref} stands ready on"
                    f" its record; the draw seated"
                    f" {refs.get('grouping_ref', 'another grouping')}"
                    " ahead of it in the record's order at this"
                    " occasion")
        return (f"the grouping {umbrella_ref} stands ready on its"
                f" record; {desk}'s refill at this occasion stood"
                f" unfilled ({refs.get('reason', 'no seat')}) — the"
                " grouping awaits its desk's next seat")

    def _dispose_discharge_wakes(self, result):
        """The discharge class's consumption: the
        draw's occasion is the read a grouping-
        discharged wake disposes against (GR #1890,
        under GR #1855's disposition discipline). A
        wake whose grouping this cycle seated ends
        acted; a wake at a desk this cycle answered
        ends no-act with the grouping's standing in
        plain words; a wake whose desk saw no draw
        occasion this cycle stands undisposed, for
        its own desk's next occasion — the disposition
        is never written against a read that did not
        happen."""
        wakes = self._rows(
            "SELECT id, issue_id, refs FROM wake_entries"
            " WHERE kind = %s AND disposition IS NULL ORDER BY id",
            (domainwake.KIND_GROUPING_DISCHARGED,),
        )
        for wake in wakes:
            refs = wake["refs"] or {}
            umbrella_ref = (f"{refs.get('repo', '?')}"
                            f"#{refs.get('number', '?')}")
            umbrella_id = int(wake["issue_id"])
            if umbrella_id in self._cycle_seated:
                reason = ("the draw seated it at this occasion — "
                          + self._cycle_seated[umbrella_id])
                domainwake.dispose_wake_in(
                    self.db, int(wake["id"]), "acted", reason=reason)
                result.discharges.append(WakeDisposition(
                    int(wake["id"]), umbrella_ref, "acted", reason))
                continue
            row = self._row(
                "SELECT repository_id FROM issues WHERE id = %s",
                (umbrella_id,))
            desk = (self._grouping_desk(row["repository_id"])
                    if row else None)
            if desk is None or desk not in self._cycle_desks:
                continue
            reason = self._discharge_standing(
                umbrella_id, umbrella_ref, desk,
                self._cycle_desks[desk])
            domainwake.dispose_wake_in(
                self.db, int(wake["id"]), "no-act", reason=reason)
            result.discharges.append(WakeDisposition(
                int(wake["id"]), umbrella_ref, "no-act", reason))
