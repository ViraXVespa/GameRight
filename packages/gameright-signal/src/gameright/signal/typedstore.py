"""The typed store (GR #1565): the chain's facts in typed
tables, in the journal's own database.

The re-derivation's store form, from the Author's correction
of the hop account (GR #1565's face, 2026-12-20): the journal
was one append-only log with derived caches bolted on beside
it, and the fold machinery existed to compensate — two parity
derivations re-reading an undifferentiated stream and
diverging on schedule (the GR #1539–#1542 family). In the
re-derived form the store carries its facts typed:

- ``typed_issues`` — the boards' standing state as the chain
  knows it: one row per issue, maintained at the boundary by
  both intake paths (webhook payloads table their issue
  object; the reconciliation poll tables its snapshots whole).
- ``typed_claims`` — claim standing: one row per (repo,
  issue, agent) hold, taken and released. Who holds what is a
  query over this table, not a fold over comment text.
- ``typed_deliveries`` — delivery as rows: a wake or a signal
  addressed to a desk is an insert; its delivery is a select;
  its acknowledgement is the row's ``delivered_at``. The file
  inbox's write-and-read-back is this table's insert-and-
  select in the same store, without the files.
- ``typed_evaluations`` — the evaluations' own health
  (GR #1562's carried need): every evaluation of a chain
  component records its outcome here, so a dead or refused
  evaluation is a named, counted state the store's readers
  see — a signal by construction, not a silence an audit
  finds later.
- ``typed_desks`` — the desk registry: desk name to the chat
  the platform's delivery addresses. Addressing is data.
- ``typed_components`` — the component and derivation
  registry (GR #1560's carried mechanism): the chain's
  standing components as rows, so the drawn set the page
  renders derives from the store's registry, never from a
  census enumeration.

The journal's events table stands as the movements record —
the history the chain verifies and audits. What retires is
not the record but the compensation: state that the tables
carry is answered by query, in one derivation — the store's.

The store lives in the journal's own database: for a
Postgres journal, the same DSN (the typed tables stand beside
``events``); for a SQLite journal, the same file; for a JSONL
journal, a sibling SQLite file the journal's path names. One
deployment, one database, one derivation.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import time
from pathlib import Path

from .conventions import parse_claim
from .journal import journal_backend_for
from .sources import IssueRecord

_CLAIM_LABEL = "claimed"
_AGENT_RE = re.compile(r"(?im)^Agent:\s*(.+?)\s*$")

#: The chain's standing components, as the registry's seed
#: (GR #1560's carried set: the deployment updater and the
#: publish door stand in both forms; the staffing derivation
#: and the wake delivery stand in their re-derived forms).
#: A component that lands registers itself in the deployment
#: act; this seed states the set the re-derivation carries.
COMPONENT_SEED: tuple[tuple[str, str, str], ...] = (
    ("journal-store", "store", "the typed store and the movements record it stands beside"),
    ("signal-serve", "process", "the publish endpoint and webhook receiver"),
    ("github-access-token", "credential", "the deployment's GitHub access, held on the journal's host — the chain's reads out to the board (GR #1586)"),
    ("github-webhook", "ingress", "GitHub deliveries — the gateway to GitHub, the board facts' store"),
    ("emit-door", "ingress", "POST /events — the reported-movement door"),
    ("publish-door", "ingress", "POST /events from outside the house (GR #1560 G7)"),
    ("staffing-evaluation", "derivation", "the pool-staffing comparison, over the store at zero GitHub calls"),
    ("board-router", "derivation", "board events matched to desks and holders, as a query over the claims table"),
    ("wiring-consumer", "consumer", "the wiring spec's conditions over the journal"),
    ("queue-poller", "ingress", "the GPU queue's movements"),
    ("runtime-poller", "ingress", "the worker runtime's movements"),
    ("board-reconciler", "consumer", "board state read against the chain's record"),
    ("deployment-updater", "process", "landed main carried to the deployment (GR #1560 G3)"),
    ("wake-delivery", "delivery", "delivery rows carried to desks' chats by the platform's addressed delivery"),
    ("signal-page", "surface", "the diagnostic page"),
)

_SQLITE_DDL = (
    """
    CREATE TABLE IF NOT EXISTS typed_issues (
        repo TEXT NOT NULL, number INTEGER NOT NULL,
        title TEXT NOT NULL DEFAULT '', state TEXT NOT NULL DEFAULT 'open',
        labels TEXT NOT NULL DEFAULT '[]', milestone TEXT NOT NULL DEFAULT '',
        updated_at REAL NOT NULL DEFAULT 0,
        body TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (repo, number)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_issue_labels (
        repo TEXT NOT NULL, number INTEGER NOT NULL,
        label TEXT NOT NULL,
        PRIMARY KEY (repo, number, label),
        FOREIGN KEY (repo, number) REFERENCES typed_issues(repo, number)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS typed_issues_repo_number
        ON typed_issues(repo, number)
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_claims (
        repo TEXT NOT NULL, number INTEGER NOT NULL,
        agent TEXT NOT NULL DEFAULT '',
        taken_at REAL NOT NULL DEFAULT 0, released_at REAL,
        PRIMARY KEY (repo, number, agent),
        FOREIGN KEY (repo, number) REFERENCES typed_issues(repo, number)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_deliveries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        desk TEXT NOT NULL, chat_id TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '',
        refs TEXT NOT NULL DEFAULT '{}',
        created_at REAL NOT NULL DEFAULT 0, delivered_at REAL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_evaluations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        component TEXT NOT NULL, at REAL NOT NULL DEFAULT 0,
        outcome TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '',
        dead_letters INTEGER NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_desks (
        desk TEXT PRIMARY KEY, chat_id TEXT NOT NULL DEFAULT ''
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_components (
        name TEXT PRIMARY KEY, kind TEXT NOT NULL DEFAULT '',
        detail TEXT NOT NULL DEFAULT ''
    )
    """,
)

_POSTGRES_DDL = tuple(
    stmt.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGSERIAL PRIMARY KEY")
    for stmt in _SQLITE_DDL
)


def _agent_of(body: str) -> str:
    match = _AGENT_RE.search(body or "")
    return match.group(1).strip() if match else ""


def claim_transition(body: str) -> tuple[str, str] | None:
    """The claim movement one comment body carries, in the
    boards' own grammar: ``(agent, "taken")`` or
    ``(agent, "released")``, or None where the comment is no
    claim. The marker forms name the agent on their ``Agent:``
    line; the §4.1 claim record names its claimant. One
    reading of the grammar, at the boundary — the folds that
    used to re-read comment text at evaluation time read the
    claims table this feeds instead."""
    text = body or ""
    stripped = text.lstrip()
    for marker, verb in (("/claim", "taken"), ("/release", "released")):
        if stripped.startswith(marker):
            return (_agent_of(text), verb)
    record = parse_claim(text)
    if record is not None:
        return (record.claimant, "taken")
    return None


#: The typed open's lock bound (GR #1687, in GR #1685's
#: proven form on the journal side): every lock the open's
#: schema window waits for is waited for at most this long
#: per statement. A window that meets a wedged reader — a
#: transaction left standing open on a typed table — fails
#: its statement inside the bound instead of hanging, and
#: the open retries its window whole up to the attempts
#: below before refusing with
#: :class:`TypedStoreOpenLockTimeout`. The bound is the
#: open's session only; it is lifted before the window
#: commits, so the serving connection carries none of it.
OPEN_LOCK_TIMEOUT_SECONDS = 10.0
OPEN_ATTEMPTS = 3
OPEN_RETRY_PAUSE_SECONDS = 2.0


class TypedStoreOpenLockTimeout(RuntimeError):
    """The typed store's schema could not be stood inside
    the open's stated lock bound (GR #1687): a lock the
    open's window needs stayed held through every bounded
    attempt — the wedged-reader state, named instead of
    waited out. Raised by the open; the caller's supervision
    retries the open whole, and a later open succeeds once
    the holding transaction closes or is cleared."""


class TypedStore:
    """The typed tables over one database: the journal's own,
    by the journal reference that names it."""

    def __init__(self, ref: str | Path):
        self._lock = threading.Lock()
        backend = journal_backend_for(ref)
        if backend == "postgres":
            try:
                import psycopg
            except ImportError as exc:  # pragma: no cover - the extra is the cure
                raise RuntimeError(
                    "the typed store over a Postgres journal needs the psycopg "
                    "driver — install the postgres extra: "
                    "pip install 'gameright-signal[postgres]'"
                ) from exc
            self._pg = True
            self._lock_not_available = psycopg.errors.LockNotAvailable
            self._db = psycopg.connect(str(ref))
            try:
                self._open_schema(_POSTGRES_DDL)
            except Exception:
                self._db.close()
                raise
        else:
            self._pg = False
            path = Path(str(ref))
            if backend == "jsonl":
                path = Path(str(ref) + ".typed.db")
            path.parent.mkdir(parents=True, exist_ok=True)
            self._db = sqlite3.connect(str(path), timeout=30.0, check_same_thread=False)
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA busy_timeout=30000")
            self._db.execute("PRAGMA foreign_keys=ON")
            for statement in _SQLITE_DDL:
                self._db.execute(statement)
            self._ensure_issue_body()
            self._db.commit()

    # -- the open's schema window (GR #1687) ---------------
    # The open stands its schema inside a stated lock
    # bound, in GR #1685's proven form: the window whole is
    # retried on a lock timeout — its statements are
    # idempotent, so a retry re-states nothing that landed —
    # and exhaustion of the attempts is the named refusal.
    # The window's one lock a standing reader blocks is the
    # body column's ALTER (AccessExclusive on typed_issues);
    # before this bound an open that owed it queued behind
    # any reader resting idle in transaction on the typed
    # tables, without limit.

    def _open_schema(self, ddl) -> None:
        """Stand the schema, inside the open's stated lock
        bound: the window whole is retried on a lock timeout,
        and exhaustion of the attempts is the named
        refusal."""
        for attempt in range(OPEN_ATTEMPTS):
            try:
                self._db.execute(
                    f"SET lock_timeout = '{OPEN_LOCK_TIMEOUT_SECONDS:.0f}s'")
                for statement in ddl:
                    self._db.execute(statement)
                self._ensure_issue_body()
                # The bound was the open's; the serving
                # connection carries none of it.
                self._db.execute("SET lock_timeout = '0'")
                self._db.commit()
                return
            except self._lock_not_available:
                try:
                    self._db.rollback()
                except Exception:
                    pass  # the refusal below names the state
                if attempt + 1 < OPEN_ATTEMPTS:
                    time.sleep(OPEN_RETRY_PAUSE_SECONDS)
        raise TypedStoreOpenLockTimeout(
            "the typed store's schema could not be stood inside "
            f"{OPEN_ATTEMPTS} bounded attempts "
            f"({OPEN_LOCK_TIMEOUT_SECONDS:.0f}s per lock wait): "
            "a lock the open's window needs stayed held — a "
            "reader transaction stands open on the typed "
            "tables (GR #1687)")

    # -- plumbing ------------------------------------------

    def _q(self, sql: str) -> str:
        return sql.replace("?", "%s") if self._pg else sql

    def _exec(self, sql: str, params: tuple = ()):
        return self._db.execute(self._q(sql), params)

    def _commit(self) -> None:
        self._db.commit()

    def _close_read(self) -> None:
        """End a read's transaction (GR #1687, in GR #1685's
        proven form): the driver leaves a read's transaction
        open until a commit or rollback, and an open
        transaction holds the locks its reads took — the
        store's own readers rested in that state between
        operations, and an open-time ALTER needing a typed
        table's exclusive lock queued behind them without
        bound. A read has nothing to keep, so it rolls back:
        the connection returns to idle holding nothing. On
        the SQLite branch no transaction stands open after a
        read, and the rollback is the no-op it is there."""
        self._db.rollback()

    def _ensure_issue_body(self) -> None:
        """A database created before the body column gains it.
        The label rows and the claim reference are in the
        CREATE for a new database. Rewriting a live journal
        is a separate, named step and does not run here."""
        if self._pg:
            rows = self._exec(
                "SELECT column_name FROM information_schema.columns"
                " WHERE table_name = 'typed_issues'"
            ).fetchall()
            names = {str(row[0]) for row in rows}
        else:
            rows = self._exec("PRAGMA table_info(typed_issues)").fetchall()
            names = {str(row[1]) for row in rows}
        if names and "body" not in names:
            self._exec(
                "ALTER TABLE typed_issues ADD COLUMN body TEXT NOT NULL DEFAULT ''"
            )

    def close(self) -> None:
        with self._lock:
            self._db.close()

    # -- issues ---------------------------------------------

    def table_issue_row(self, record: dict) -> None:
        """Stand one issue record's row: the board's standing
        state for the issue, as the boundary read it. The
        record is a sources.py record_dict (or the same shape
        read from a webhook payload)."""
        labels = [str(x) for x in (record.get("labels") or [])]
        repo = str(record.get("repo") or "")
        number = int(record.get("number") or 0)
        with self._lock:
            self._exec(
                "INSERT INTO typed_issues (repo, number, title, state, labels,"
                " milestone, updated_at, body) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT (repo, number) DO UPDATE SET title = excluded.title,"
                " state = excluded.state, labels = excluded.labels,"
                " milestone = excluded.milestone, updated_at = excluded.updated_at,"
                " body = excluded.body",
                (
                    repo, number,
                    str(record.get("title") or ""), str(record.get("state") or "open"),
                    json.dumps(labels),
                    str(record.get("milestone") or ""),
                    float(record.get("updated_at") or 0.0),
                    str(record.get("body") or ""),
                ),
            )
            self._exec(
                "DELETE FROM typed_issue_labels WHERE repo = ? AND number = ?",
                (repo, number),
            )
            for label in labels:
                self._exec(
                    "INSERT INTO typed_issue_labels (repo, number, label)"
                    " VALUES (?, ?, ?)",
                    (repo, number, label),
                )
            self._commit()

    def table_issue_claims(self, record: dict, *, claim_via: str = "comment") -> None:
        """Recompute one issue's claim standing from a complete
        record — the reconciliation poll's snapshots are whole,
        so the table's claims for the issue become the record's:
        the ``claimed`` label on a label board, the claim
        comments' grammar on a comment board."""
        repo = str(record.get("repo") or "")
        number = int(record.get("number") or 0)
        standing: dict[str, float] = {}
        if claim_via == "label":
            if _CLAIM_LABEL in (record.get("labels") or []):
                standing[""] = float(record.get("updated_at") or 0.0)
        else:
            comments = sorted(
                record.get("comments") or [], key=lambda c: float(c.get("created_at") or 0.0)
            )
            for comment in comments:
                transition = claim_transition(str(comment.get("body") or ""))
                if transition is None:
                    continue
                agent, verb = transition
                agent = agent or str(comment.get("author") or "")
                at = float(comment.get("created_at") or 0.0)
                if verb == "taken":
                    standing[agent] = at
                else:
                    standing.pop(agent, None)
        with self._lock:
            self._exec("DELETE FROM typed_claims WHERE repo = ? AND number = ?", (repo, number))
            for agent, at in standing.items():
                self._exec(
                    "INSERT INTO typed_claims (repo, number, agent, taken_at, released_at)"
                    " VALUES (?, ?, ?, ?, NULL)",
                    (repo, number, agent, at),
                )
            self._commit()

    def table_comment_claim(self, repo: str, number: int, body: str,
                            author: str, created_at: float) -> None:
        """Fold one comment's claim movement into the table —
        the webhook path's claim maintenance, one delivery at a
        time. A comment carrying no claim changes nothing."""
        transition = claim_transition(body)
        if transition is None:
            return
        agent, verb = transition
        agent = agent or author
        if verb == "taken":
            self.set_claim(repo, number, agent, taken=True, at=created_at)
        else:
            self.set_claim(repo, number, agent, taken=False, at=created_at)

    def issue_records(self, repo: str) -> list[IssueRecord]:
        """The board as the store stands it, in the sources'
        own record shape: the staffing comparison's board. A
        standing claim stands in the record's labels as the
        ``claimed`` label — the claim grammar's board-neutral
        form — so the comparison's claimed reading is the
        table's answer, and no comment text is re-read."""
        claimed = {
            (r, n) for (r, n, _a) in self.standing_claims() if r == repo
        }
        with self._lock:
            rows = self._exec(
                "SELECT repo, number, title, state, milestone, updated_at, body"
                " FROM typed_issues WHERE repo = ? ORDER BY number",
                (repo,),
            ).fetchall()
            label_rows = self._exec(
                "SELECT number, label FROM typed_issue_labels"
                " WHERE repo = ? ORDER BY label",
                (repo,),
            ).fetchall()
            self._close_read()
        by_number: dict[int, list[str]] = {}
        for number, label in label_rows:
            by_number.setdefault(int(number), []).append(str(label))
        records = []
        for r, n, title, state, milestone, updated, body in rows:
            labels = tuple(by_number.get(int(n), ()))
            if (r, n) in claimed and _CLAIM_LABEL not in labels:
                labels = labels + (_CLAIM_LABEL,)
            records.append(IssueRecord(
                repo=r, number=int(n), title=title, state=state,
                labels=labels, milestone=milestone,
                updated_at=float(updated or 0.0), body=str(body or ""),
            ))
        return records

    def issue_record(self, repo: str, number: int) -> IssueRecord | None:
        for record in self.issue_records(repo):
            if record.number == number:
                return record
        return None

    def issues_table_empty(self, repo: str) -> bool:
        with self._lock:
            row = self._exec(
                "SELECT COUNT(*) FROM typed_issues WHERE repo = ?", (repo,)
            ).fetchone()
            self._close_read()
        return int(row[0]) == 0

    # -- claims ----------------------------------------------

    def set_claim(self, repo: str, number: int, agent: str, *,
                  taken: bool, at: float) -> None:
        with self._lock:
            if taken:
                self._exec(
                    "INSERT INTO typed_claims (repo, number, agent, taken_at, released_at)"
                    " VALUES (?, ?, ?, ?, NULL)"
                    " ON CONFLICT (repo, number, agent) DO UPDATE SET"
                    " taken_at = excluded.taken_at, released_at = NULL",
                    (repo, int(number), agent, float(at)),
                )
            else:
                self._exec(
                    "UPDATE typed_claims SET released_at = ?"
                    " WHERE repo = ? AND number = ? AND agent = ? AND released_at IS NULL",
                    (float(at), repo, int(number), agent),
                )
            self._commit()

    def standing_claims(self) -> list[tuple[str, int, str]]:
        """Every standing hold: (repo, number, agent) rows —
        routing's matching read, as a query."""
        with self._lock:
            rows = self._exec(
                "SELECT repo, number, agent FROM typed_claims"
                " WHERE released_at IS NULL ORDER BY repo, number, agent"
            ).fetchall()
            self._close_read()
        return [(str(r), int(n), str(a)) for r, n, a in rows]

    def holders(self, repo: str, number: int) -> list[str]:
        """Who holds this issue, by the claims table — the
        router's question, answered by the store."""
        return [a for (r, n, a) in self.standing_claims() if r == repo and n == number]

    # -- deliveries -------------------------------------------

    def register_desk(self, desk: str, chat_id: str) -> None:
        with self._lock:
            self._exec(
                "INSERT INTO typed_desks (desk, chat_id) VALUES (?, ?)"
                " ON CONFLICT (desk) DO UPDATE SET chat_id = excluded.chat_id",
                (desk, chat_id),
            )
            self._commit()

    def desk_chat(self, desk: str) -> str | None:
        with self._lock:
            row = self._exec(
                "SELECT chat_id FROM typed_desks WHERE desk = ?", (desk,)
            ).fetchone()
            self._close_read()
        return str(row[0]) if row and row[0] else None

    def desks(self) -> list[dict]:
        with self._lock:
            rows = self._exec("SELECT desk, chat_id FROM typed_desks ORDER BY desk").fetchall()
            self._close_read()
        return [{"desk": str(d), "chat_id": str(c)} for d, c in rows]

    def add_delivery(self, *, desk: str, kind: str, summary: str,
                     refs: dict, at: float, chat_id: str = "") -> int:
        """Write one delivery row: the wake's carrier in the
        re-derived form. The chat the platform addresses is
        resolved from the desk registry at write time and
        stands on the row, so the row is the whole delivery
        fact."""
        chat = chat_id or self.desk_chat(desk) or ""
        sql = (
            "INSERT INTO typed_deliveries (desk, chat_id, kind, summary, refs,"
            " created_at, delivered_at) VALUES (?, ?, ?, ?, ?, ?, NULL)"
        )
        params = (desk, chat, kind, summary,
                  json.dumps(refs or {}, sort_keys=True), float(at))
        with self._lock:
            if self._pg:
                row = self._exec(sql + " RETURNING id", params).fetchone()
                self._commit()
                return int(row[0])
            cur = self._exec(sql, params)
            self._commit()
            return int(cur.lastrowid)

    def undelivered(self, desk: str | None = None) -> list[dict]:
        sql = ("SELECT id, desk, chat_id, kind, summary, refs, created_at"
               " FROM typed_deliveries WHERE delivered_at IS NULL")
        params: tuple = ()
        if desk is not None:
            sql += " AND desk = ?"
            params = (desk,)
        sql += " ORDER BY id"
        with self._lock:
            rows = self._exec(sql, params).fetchall()
            self._close_read()
        return [
            {"id": int(i), "desk": d, "chat_id": c, "kind": k, "summary": s,
             "refs": json.loads(r or "{}"), "created_at": float(at or 0.0)}
            for i, d, c, k, s, r, at in rows
        ]

    def mark_delivered(self, ids: list[int], at: float) -> int:
        marked = 0
        with self._lock:
            for delivery_id in ids:
                cur = self._exec(
                    "UPDATE typed_deliveries SET delivered_at = ?"
                    " WHERE id = ? AND delivered_at IS NULL",
                    (float(at), int(delivery_id)),
                )
                marked += int(cur.rowcount or 0)
            self._commit()
        return marked

    # -- evaluations (GR #1562's carried need) -----------------

    def record_evaluation(self, component: str, *, at: float, outcome: str,
                          detail: str = "", dead_letters: int = 0) -> None:
        """One evaluation's outcome, standing in the store:
        ``ok``, ``refused`` (the read it stood on carried
        unreadable rows), or ``failed``. A component whose
        evaluations stop is read from this table's silence
        against its cadence — the evaluation's health is the
        store's fact, not an auditor's inference."""
        with self._lock:
            self._exec(
                "INSERT INTO typed_evaluations (component, at, outcome, detail,"
                " dead_letters) VALUES (?, ?, ?, ?, ?)",
                (component, float(at), outcome, detail, int(dead_letters)),
            )
            self._commit()

    def last_evaluation(self, component: str) -> dict | None:
        with self._lock:
            row = self._exec(
                "SELECT at, outcome, detail, dead_letters FROM typed_evaluations"
                " WHERE component = ? ORDER BY id DESC LIMIT 1",
                (component,),
            ).fetchone()
            self._close_read()
        if row is None:
            return None
        return {"at": float(row[0]), "outcome": str(row[1]),
                "detail": str(row[2]), "dead_letters": int(row[3])}

    def unreadable_rows(self, component: str) -> int:
        """The unreadable rows standing against a component's
        evaluations — the poison-event class of GR #1562,
        counted in the store rather than retried in silence."""
        with self._lock:
            row = self._exec(
                "SELECT COALESCE(SUM(dead_letters), 0) FROM typed_evaluations"
                " WHERE component = ?",
                (component,),
            ).fetchone()
            self._close_read()
        return int(row[0] or 0)

    # -- the component registry (GR #1560's carried mechanism) --

    def register_component(self, name: str, kind: str, detail: str = "") -> None:
        with self._lock:
            self._exec(
                "INSERT INTO typed_components (name, kind, detail) VALUES (?, ?, ?)"
                " ON CONFLICT (name) DO UPDATE SET kind = excluded.kind,"
                " detail = excluded.detail",
                (name, kind, detail),
            )
            self._commit()

    def seed_components(self) -> None:
        """Stand the registry's seed: the re-derivation's
        component set. Idempotent — a standing row's edited
        detail is the deployment's, and the seed does not
        overwrite it."""
        with self._lock:
            for name, kind, detail in COMPONENT_SEED:
                self._exec(
                    "INSERT INTO typed_components (name, kind, detail)"
                    " VALUES (?, ?, ?) ON CONFLICT (name) DO NOTHING",
                    (name, kind, detail),
                )
            self._commit()

    def components(self) -> list[dict]:
        with self._lock:
            rows = self._exec(
                "SELECT name, kind, detail FROM typed_components ORDER BY name"
            ).fetchall()
            self._close_read()
        return [{"name": str(n), "kind": str(k), "detail": str(d)} for n, k, d in rows]

    def drawn_set(self) -> dict:
        """The drawn set, derived from the store's registry —
        GR #1560's mechanism rule: the page's census successor
        reads the components and desks the store carries,
        never an enumeration taken by hand."""
        return {"components": self.components(), "desks": self.desks()}


def open_typed_store(journal_ref: str | Path) -> TypedStore:
    """Open the typed store a journal reference names: the
    journal's own database, by the journal's own backend."""
    return TypedStore(journal_ref)


class StoreBoard:
    """The boards as the store stands them — the GitHubSource
    shape the staffing comparison reads, with no GitHub in it.
    Its issues are the typed table's rows; its PR set stands
    empty (the staffing comparison reads no PRs, and a board
    that states only what the store carries does not invent
    the rest)."""

    def __init__(self, store: TypedStore):
        self.store = store

    def issues(self, repo: str) -> list[IssueRecord]:
        return self.store.issue_records(repo)

    def issue(self, repo: str, number: int) -> IssueRecord | None:
        return self.store.issue_record(repo, number)

    def prs(self, repo: str) -> list:
        return []

    def pr(self, repo: str, number: int):
        return None
