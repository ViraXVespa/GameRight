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

from . import claiming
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
    named with its ground. An empty pass corrected
    nothing, wrote nothing, and fired nothing."""

    corrections: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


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
    themselves exactly as the ingress's writes do."""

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

    def _act(self, notices, dead):
        result = ReconcileResult(dead_letters=list(dead))

        def cycle():
            self._stale_claims(result)
            self._orphaned_jobs(result)
            self._stranded_worktrees(result)
            self._stranded_resources(result)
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
