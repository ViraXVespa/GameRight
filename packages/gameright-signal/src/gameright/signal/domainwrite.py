"""The write side (GR #1765): the three ingress points
write the domain tables.

The settled SQL design (GR #1760, locked by the Author's
word) holds current state as the record in typed domain
tables (``domainschema``, GR #1764). This module is how
state gets there: the design's three ingress points —
GitHub, the per-surface monitors, the Resource Monitor —
writing the domain tables as ordinary INSERTs and
UPDATEs, each signal in its own transaction. The
journal's write machinery has no successor here: no
append, no dedupe probe, no advisory lock. Idempotency
is the natural key of the thing recorded — an issue is
its (repository, number), a check fact is its (pull
request, name), a worker's Job is its (worker, issue,
started moment) — so a redelivered signal updates or
no-ops instead of double-recording, by the schema's own
constraints.

**NOTIFY at commit.** A write that changes a row fires
``pg_notify`` inside its transaction — delivered at
commit, never before — on the design's channels: one
channel for state changes (:data:`DOMAIN_CHANNEL`), the
claims movement carried on the claims channel
(``claiming.CLAIMS_CHANNEL``), as the journal's two
channels stood. The payload is a key, never the record:
a compact JSON object naming the table, the row, and
the row's natural name — a woken consumer re-reads
current state, exactly as the design states the notice's
terms. A write that changes nothing fires nothing: the
notice is for a change, not for a signal that arrived.
The wake surface's writes (GR #1855, ``domainwake``)
ride the same discipline on their own channel: this
side's occasioning writes — a blocker-class card's
entry, an outside opening, a death, a flag stop — land
their wake rows in the write's own transaction and fire
the wake notice with them.

**The GitHub ingress** is the boundary (GR #1722): state
arrives inbound as webhook deliveries, and no writer in
this module reads GitHub — outbound querying stands only
in the boundary law's two cases (populating a new
server; catching up after an outage), and neither is a
write path here. The intake writes what each delivery
carries:

- ``issues`` — the issue row (title, state, milestone,
  labels), upserted on its natural key. Every action
  carrying the issue writes it, except ``deleted``: the
  schema holds no deletion for an issue, and the
  delivery's fact is recorded by no row act here.
- ``issue_comment`` — a comment is not state, and the
  domain schema holds no comments table: the family's
  one domain write is the claim movement its claim form
  carries, judged by the standing derivation itself
  (``github_webhook.events_from_webhook`` — one
  derivation judges both layers, so the two cannot
  disagree about what a comment claims). On a comment
  board, a claim comment takes the claim for the holder
  the signal names — the claim record's claimant where a
  record stands (``conventions.parse_claim``), else the
  comment's author — and a release comment releases the
  holder's own hold. On a label board, a ``claimed``
  label transition names no holder, and the domain row's
  claim is a named holder or nothing: the label lands
  with the issue's labels, and the claim columns do not
  move. (The journal's label form stands its hold
  unnamed; a holder slot cannot state an unnamed hold,
  so the label form's claim has no domain landing —
  claims on such boards arrive through the assignment
  act, GR #1766, which names its holder by construction.)
- ``pull_request`` — the pull request row (title, state
  — ``merged`` where the delivery states the merge —
  and head), upserted on its natural key.
- ``check_run`` — the run's fact merged onto each
  standing pull request's ``checks`` jsonb, keyed by the
  run's name: check name -> state, conclusion,
  updated_at, and the head the run ran on (GR #1899 —
  the verdict judges the set against the row's standing
  head, and a delivery moving that head turns the set
  over in the pull-request upsert), updated in place by
  the delivery. Its
  targets are derived from the delivery's own facts in
  two forms (GR #1852): the delivery's named targets,
  and the standing rows in its repository whose head
  is the run's ``head_sha`` — the named form is
  GitHub's association, computed against the PRs
  standing open, so it ends at a PR's close and a
  carriage keyed on it alone froze at the merge
  instant; the head form survives the merge, and a run
  settling after it lands on the row it belongs to.
  (The settlement derivation — a head's whole check set
  judged — is the journal path's; the domain row carries
  the per-run facts the verdict composition reads, and
  judging them is the read layer's act, GR #1767.)
- ``issue_dependencies`` — the blocked-by relation,
  written from the event itself: ``blocked_by_added``
  sets the blocked issue's ``blocked_by`` to the
  blocking issue's row (each upserted under its own
  repository — the blocking issue may stand in another),
  ``blocked_by_removed`` clears it where it names that
  blocker. No outbound query stands on this path: the
  relation arrives as a signal, which is the cure for
  the reconciler's per-issue polling — that polling was
  a subscription gap, not a platform limit (recorded on
  GR #1760's face).
- The discharge (GR #1890) — a write that closes a
  card a staged grouping's member stands blocked by
  (the ``issues`` write landing the closed state
  against a row that stood open), or that removes the
  relation outright, discharges it in the same
  transaction: the member's ``blocked_by`` clears —
  a satisfied relation does not stand — and a
  ``grouping-discharged`` wake lands naming the
  grouping, for the draw's next occasion to read.
  A discharge with no staged grouping behind it
  lands no wake and clears nothing here.
- ``sub_issues`` — the parentage relation, the same
  form: ``parent_issue_added`` / ``sub_issue_added``
  set the sub-issue's ``parent_id`` (its level derived
  by the row's own trigger, the Author's two-column
  form), the removed actions clear it where it names
  that parent.
- ``pull_request_review_comment`` — no domain write: a
  review comment is not state, and its claim form, if
  one were written there, would stand against a pull
  request — the claim's home is the issue row, and a
  pull request's claim is the assignment act's terrain.
  Named here so the family's silence is a stated form,
  not an oversight.

**The per-surface writers** land the Surface Adapter's
and Monitor's derivations (GR #1723, GR #1724) and the
runtime adapter's lifecycle vocabulary — reported and
observed alike, one writer for the one vocabulary — as
writes on ``workers`` and ``work_records``:

- ``worker.started`` stands the worker's row open (its
  parent joined by name where the event names one) and
  opens the Job — a work_records row — where the event
  names an issue the domain tracks; a start naming no
  tracked issue opens no Job, because the Job's item is
  a foreign key, not a string. The started event's own
  moment is the Job's natural key with its worker and
  issue: a redelivered start opens nothing twice.
- The desk join (GR #1817): where a started event
  names no parent, the worker's parent is derived
  from the event's own ``sub_contact`` — the fold's
  derivation carried into the writer — joining a row
  already standing under the desk's name; the
  derivation mints no root and guesses no parent, and
  it runs at the worker's close as well, so a seat
  that landed parentless joins its desk when its
  finish lands. The flat emission form carries no
  parent field, and a desk join that depends on a
  field one standing form cannot carry seats no
  worker that form brings.
- ``worker.finished`` closes the worker's standing and
  its open Job (the moment and the outcome stamped
  together, as the schema's CHECK requires; the proof
  the event carries rides the row) and clears every
  claim the worker holds — the automated table clear at
  the claim layer (GR #1823): the claim pair clears on
  each held issue row in the finish's own transaction,
  the declaim carried on the claims channel as the
  holder's own release carries it, so no claim stands
  held by a finished worker out of this path. (The
  reconciler's stale-claim correction stands as the
  guard for a finish that never lands here at all.)
- ``worker.departed`` / ``worker.died`` close the same
  way, the outcome naming the manner.
- ``worker.flag_stopped`` writes the ``flag_stops``
  row the event states (worker, species, act, tree,
  the stop's moment); ``worker.flag_cleared`` stamps
  its clearance on the standing open stop.
- ``worker.activity`` writes nothing: an activity line
  is the readable supply, not state, and no domain table
  holds it. Stated, not skipped silently.
- The launcher's terminal write (``worker_exit``,
  GR #1822) is this side's other worker act, and it is
  not an event: the launcher (``domainlaunch``) holds a
  process the house called, and its observed exit lands
  here so the notice and the twins stand as they do for
  every write. A clean finish writes the close above; a
  death writes its own standing — ``died``, with the
  exit state on the row — distinct from a *reported*
  death (the ``worker.died`` event a surface derives,
  which closes the worker as finished with the manner
  named on its Job): the launcher's death is the house's
  own observation, and its row must stand un-dissolved
  in the current set — the noticing's condition and the
  revival rule read it there — until a revival or a
  desk act resolves it.

**The Resource Monitor's writers** land the resource
queue system's own carriage (GR #1726 — the lifecycle
facts ``resourcequeue`` journals today) as rows in
``resource_queue``, and the worktree pool's movements
(GR #1731) as rows in ``worktree_queue``:

- A queue transition matches its row by the carriage's
  natural key — queue, class, submitter, and the
  submit's own stamp for the queued act; the standing
  non-terminal row for the acts that follow it. A
  ``started`` with no standing row writes nothing and
  says so: the carriage's earlier half stands outside
  this act, and no queued moment is fabricated for it.
  A refusal is its own row, carrying its reason, as the
  receipts rule states failures.
- A pool movement names its tree by path: ``prepared``
  enters the entry (an entry stands only once its
  preparation is done — the queue doctrine as table
  shape), ``assigned`` takes it (and links the Job that
  took it where the worker's open Job stands),
  ``released`` and ``quarantined`` retire it to
  ``spent`` — the schema's three states are the design's,
  and the two retirements are distinguished in the
  pool's own record, not in the queue's states.

**The flow law's record** — every writer in the shipped
signal system classified against the three ingress
points, in this layer's terms — stands on GR #1765's
face, as GR #1727's maintained record re-stated. This
module is the classification's built half; the writers
it names with no domain home (the staffing evaluation's
events, the question defaults, the figure pass's
corrections) stand named there with their ground, not
assumed away.

The draft's four open questions stand open: no writer
here builds a raw intake (the first question) — a
delivery is processed into domain rows in its own
transaction and not retained — and none of the other
three is touched.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone

from . import claiming, domainwake
from .conventions import parse_claim
from .github_webhook import events_from_webhook
from .githubadapter import (
    CLAIM_LABEL,
    CLAIM_VIA_LABEL,
    AdapterConfig,
    parse_ts,
)
from .statefold import desk_name

#: The domain layer's state-change channel: one channel
#: for state changes, the claims movement carried on the
#: claims channel beside it — the journal's two-channel
#: pattern, surviving by name as the design states.
DOMAIN_CHANNEL = "gameright_domain"

#: The resource queues the schema stands: the Resource
#: Monitor's one system, two entries (GR #1726), named
#: as the schema's CHECK names them.
RESOURCE_QUEUES = ("gpu", "heavy-cpu")


def domain_payload(table: str, row_id: int, key: str) -> str:
    """The stated NOTIFY payload for one state
    change: a compact JSON object naming the table, the
    row's id, and the row's natural name — a key, never
    the record, in the journal channel's own form."""
    return json.dumps(
        {"table": table, "id": int(row_id), "key": key},
        sort_keys=True, separators=(",", ":"),
    )


def claim_payload(repo: str, number: int, worker: str,
                  action: str, at: float) -> str:
    """The stated NOTIFY payload for one claim
    movement on the domain layer: the issue, the worker,
    the action, and the movement's moment — the claims
    channel's own form (``claiming.notice_payload``),
    minus the journal seq this layer does not carry: its
    movements are rows, and the notice names the row's
    movement so a woken consumer re-reads the row."""
    return json.dumps(
        {"repo": repo, "number": int(number), "worker": worker,
         "action": action, "at": float(at)},
        sort_keys=True, separators=(",", ":"),
    )


def _ts(epoch: float) -> datetime:
    return datetime.fromtimestamp(float(epoch), timezone.utc)


def _stamp(value) -> datetime | None:
    """A GitHub ISO stamp (or an epoch) as the datetime
    the columns carry; None where the value states no
    moment."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return _ts(value)
    return _ts(parse_ts(str(value)))


# ----------------------------------------------------------------
# Row helpers: the natural keys' keepers. Each runs inside
# the caller's transaction and commits nothing itself.
# ----------------------------------------------------------------


def ensure_repository(db, full_name: str) -> int:
    """The repository row for "owner/name", standing or
    created: the (owner, name) natural key is the
    schema's own unique, and the upsert's no-op update
    returns the standing row's id on either path."""
    owner, _, name = str(full_name).partition("/")
    row = db.execute(
        "INSERT INTO repositories (owner, name) VALUES (%s, %s)"
        " ON CONFLICT (owner, name) DO UPDATE SET name = EXCLUDED.name"
        " RETURNING id",
        (owner, name),
    ).fetchone()
    return int(row[0])


def ensure_worker(db, name: str, *, kind: str = "") -> int:
    """The worker row for a name, standing or created.
    Workers carry no unique on the name — identity here
    is the name the signal states, and the first row
    standing under it is the worker it names."""
    row = db.execute(
        "SELECT id FROM workers WHERE name = %s ORDER BY id LIMIT 1",
        (str(name),),
    ).fetchone()
    if row is not None:
        return int(row[0])
    row = db.execute(
        "INSERT INTO workers (name, kind) VALUES (%s, %s) RETURNING id",
        (str(name), kind),
    ).fetchone()
    return int(row[0])


def _timestamptz(value: object) -> str | None:
    """A delivery's moment as text PostgreSQL accepts, or
    None when the delivery carries none. A zero epoch and
    an empty string are absent — the column stays null,
    and a later read that needs the moment fails named
    rather than inventing one."""
    if value is None or value is False:
        return None
    if isinstance(value, (int, float)):
        if value <= 0:
            return None
        return datetime.fromtimestamp(
            float(value), timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
    text = str(value).strip()
    if not text or text in {"0", "0.0"}:
        return None
    return text


def upsert_issue(db, repository_id: int, issue: dict, *,
                 with_labels: bool = True) -> int:
    """The issue row for one issue record, on its
    (repository, number) natural key: title, state, and
    milestone updated in place. The relation columns
    (``blocked_by``, ``parent_id``) and the claim columns
    are their own writes' acts and are never clobbered
    by a state write. Labels, where carried, replace the
    row's set whole — a delivery states the issue's
    labels as they stand, not a delta.

    The window moments (GR #1845) land with the state.
    ``opened_at`` is kept once it stands — a later
    delivery that omits ``created_at`` does not wipe it.
    ``closed_at`` follows the delivery: an open issue
    clears it. ``body`` is written when the delivery
    carries the key, and left standing when it does not,
    so a bare ensure does not erase a body already read.

    The record's own ``updated_at`` lands with it
    (GR #1802), held monotonically — the greatest the
    write side has seen for the record — so a delivery
    carrying none, or an older one arriving after a
    newer, never moves the row's stamp backwards: the
    catch-up's watermark is read off these stamps, and
    a stamp that could retreat would unbound the gap
    it measures."""
    milestone = (issue.get("milestone") or {}).get("title", "")
    state = str(issue.get("state", "open"))
    opened_at = _timestamptz(issue.get("created_at"))
    closed_at = (
        None if state == "open" else _timestamptz(issue.get("closed_at"))
    )
    body = str(issue.get("body") or "")
    keep_body = "body" not in issue
    row = db.execute(
        "INSERT INTO issues (repository_id, number, title, state,"
        " milestone, opened_at, closed_at, body, updated_at)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
        " ON CONFLICT (repository_id, number) DO UPDATE SET"
        " title = EXCLUDED.title, state = EXCLUDED.state,"
        " milestone = EXCLUDED.milestone,"
        " opened_at = COALESCE(issues.opened_at, EXCLUDED.opened_at),"
        " closed_at = EXCLUDED.closed_at,"
        " body = CASE WHEN %s THEN issues.body ELSE EXCLUDED.body END,"
        " updated_at = GREATEST(issues.updated_at, EXCLUDED.updated_at)"
        " RETURNING id",
        (repository_id, int(issue["number"]),
         str(issue.get("title", "")), state,
         str(milestone), opened_at, closed_at, body,
         _stamp(issue.get("updated_at")), keep_body),
    ).fetchone()
    issue_id = int(row[0])
    if with_labels and isinstance(issue.get("labels"), list):
        db.execute("DELETE FROM issue_labels WHERE issue_id = %s", (issue_id,))
        for label in issue["labels"]:
            name = label.get("name") if isinstance(label, dict) else label
            if name:
                db.execute(
                    "INSERT INTO issue_labels (issue_id, label)"
                    " VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    (issue_id, str(name)),
                )
    return issue_id


def _replace_pr_files(db, pull_request_id: int, files: list) -> None:
    """The pull request's file list, replaced whole. A
    delivery states the paths as they stand. Each entry
    is a path string or a mapping carrying ``path`` or
    ``filename``."""
    db.execute(
        "DELETE FROM pull_request_files WHERE pull_request_id = %s",
        (pull_request_id,),
    )
    for item in files:
        if isinstance(item, dict):
            path = item.get("path") or item.get("filename")
        else:
            path = item
        if path:
            db.execute(
                "INSERT INTO pull_request_files (pull_request_id, path)"
                " VALUES (%s, %s) ON CONFLICT DO NOTHING",
                (pull_request_id, str(path)),
            )


def upsert_pull_request(db, repository_id: int, pr: dict) -> int:
    """The pull request row for one PR record, on its
    (repository, number) natural key: title, state, and
    head updated in place; the checks jsonb is the check
    write's own act and is never clobbered here — with
    the one exception the head's own movement states
    (GR #1899): a delivery that moves the row's head
    turns the check set over, keeping only the facts
    already attributed to the new head, because the set
    is one head's runs and a verdict derived over
    another head's runs is a verdict about nothing that
    stands. A delivery naming no head states nothing
    about the head and leaves the standing one.

    The window moments (GR #1845) land with the state.
    ``opened_at`` is kept once it stands. ``merged_at``
    follows a delivery that speaks about the merge — a
    carried ``merged_at``, a nested ``pull_request``
    object, or a ``merged`` flag — and is left standing
    when the delivery says nothing about it. An open
    pull request clears the merge moment. A delivery
    that carries ``files`` replaces the path list.

    The record's own ``updated_at`` lands with it, held
    monotonically, on the issue upsert's form
    (GR #1802)."""
    nested = pr.get("pull_request")
    nested = nested if isinstance(nested, dict) else {}
    merged_at = _timestamptz(pr.get("merged_at")) or _timestamptz(
        nested.get("merged_at")
    )
    speaks_merge = (
        "merged" in pr or "merged_at" in pr or "merged_at" in nested
    )
    merged = bool(pr.get("merged")) or merged_at is not None
    state = "merged" if merged else str(pr.get("state", "open"))
    if state == "open":
        merged_at = None
    opened_at = _timestamptz(pr.get("created_at"))
    head = str((pr.get("head") or {}).get("sha", "") or pr.get("head_sha", ""))
    turnover = None
    if head:
        standing = db.execute(
            "SELECT head, checks FROM pull_requests"
            " WHERE repository_id = %s AND number = %s",
            (repository_id, int(pr["number"])),
        ).fetchone()
        if standing is not None and standing[0] and standing[0] != head:
            turnover = {
                check_name: fact
                for check_name, fact in (standing[1] or {}).items()
                if str(fact.get("head_sha") or "") == head
            }
    row = db.execute(
        "INSERT INTO pull_requests (repository_id, number, title, state,"
        " head, opened_at, merged_at, updated_at)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
        " ON CONFLICT (repository_id, number) DO UPDATE SET"
        " title = EXCLUDED.title, state = EXCLUDED.state,"
        " head = CASE WHEN EXCLUDED.head <> '' THEN EXCLUDED.head"
        " ELSE pull_requests.head END,"
        " opened_at = COALESCE(pull_requests.opened_at, EXCLUDED.opened_at),"
        " merged_at = CASE WHEN %s THEN EXCLUDED.merged_at"
        " ELSE pull_requests.merged_at END,"
        " updated_at = GREATEST(pull_requests.updated_at,"
        " EXCLUDED.updated_at)"
        " RETURNING id",
        (repository_id, int(pr["number"]), str(pr.get("title", "")),
         state, head, opened_at, merged_at,
         _stamp(pr.get("updated_at")), speaks_merge or state == "open"),
    ).fetchone()
    pull_request_id = int(row[0])
    if turnover is not None:
        db.execute(
            "UPDATE pull_requests SET checks = %s::jsonb WHERE id = %s",
            (json.dumps(turnover), pull_request_id),
        )
    if isinstance(pr.get("files"), list):
        _replace_pr_files(db, pull_request_id, pr["files"])
    return pull_request_id


#: The design documents the status packet's db read
#: draws on (GR #1883): the roadmap text, the routes the
#: door counts derive from, and the code map the axis
#: reads beside them — the set the read names, stated
#: once here, where the writer that lands them stands.
#: The population leg lands the set whole; the push
#: trigger lands the members a delivery moves.
DESIGN_DOCUMENTS = (
    "design/roadmap.yaml",
    "design/routes.yaml",
    "design/code-map.md",
)


def upsert_repo_document(db, repository_id: int, path: str, body: str, *,
                         sha: str = "") -> int:
    """One design document for a repository, on its
    (repository, path) natural key (GR #1845). The body
    replaces the standing text, and ``read_at`` moves to
    the write. The status packet's db read draws the
    roadmap and the door map from the view over these
    rows."""
    row = db.execute(
        "INSERT INTO repo_documents (repository_id, path, body, sha)"
        " VALUES (%s, %s, %s, %s)"
        " ON CONFLICT (repository_id, path) DO UPDATE SET"
        " body = EXCLUDED.body, sha = EXCLUDED.sha, read_at = now()"
        " RETURNING id",
        (repository_id, str(path), str(body), str(sha or "")),
    ).fetchone()
    return int(row[0])


def remove_repo_document(db, repository_id: int, path: str) -> int | None:
    """A design document's removal (GR #1883): the row
    leaves the table, so the read over the view states
    the document absent — the form the read modes give a
    repository carrying no such document. Returns the
    removed row's id, or None where no row stood."""
    row = db.execute(
        "DELETE FROM repo_documents"
        " WHERE repository_id = %s AND path = %s RETURNING id",
        (repository_id, str(path)),
    ).fetchone()
    return int(row[0]) if row is not None else None


def design_paths_changed(payload: dict) -> tuple[list[str], list[str]]:
    """The design documents one push delivery moves, as
    (landed, removed) path lists (GR #1883): the union
    over the delivery's commits of their added and
    modified files, against its removed — a path both
    moved and removed in one push stands removed, the
    push's final word on it. Only a push to the
    repository's default branch carries the documents'
    standing form (the read modes read the default
    branch); a push to any other ref moves nothing here.
    A delivery naming no default branch states nothing
    this function can judge, and moves nothing."""
    repo = payload.get("repository") or {}
    default = str(repo.get("default_branch") or "")
    if not default or str(payload.get("ref") or "") != f"refs/heads/{default}":
        return [], []
    landed: set[str] = set()
    removed: set[str] = set()
    for commit in payload.get("commits") or []:
        if not isinstance(commit, dict):
            continue
        for key, acc in (("added", landed), ("modified", landed),
                         ("removed", removed)):
            for path in commit.get(key) or []:
                if str(path) in DESIGN_DOCUMENTS:
                    acc.add(str(path))
    landed -= removed
    return sorted(landed), sorted(removed)


def ensure_pull_request(db, repository_id: int, number: int) -> int:
    """The pull request row for a number, standing or
    created bare: the check write's ensure, which states
    nothing about the PR beyond its standing."""
    row = db.execute(
        "INSERT INTO pull_requests (repository_id, number) VALUES (%s, %s)"
        " ON CONFLICT (repository_id, number) DO UPDATE"
        " SET number = EXCLUDED.number"
        " RETURNING id",
        (repository_id, int(number)),
    ).fetchone()
    return int(row[0])


def issue_id_for(db, repository_id: int, number: int) -> int | None:
    row = db.execute(
        "SELECT id FROM issues WHERE repository_id = %s AND number = %s",
        (repository_id, int(number)),
    ).fetchone()
    return int(row[0]) if row is not None else None


# ----------------------------------------------------------------
# The writer: one act per signal, notices at commit.
# ----------------------------------------------------------------


class DomainWriter:
    """The write side over one Postgres connection. One
    act at a time per writer: each public method is one
    signal's transaction — its writes, its notices fired
    inside the transaction (delivered at commit), and
    the commit itself; a failure rolls the whole act
    back, so a signal lands whole or not at all. The
    connection is the caller's; this module stands no
    store of its own over it (the schema's form,
    ``domainschema.apply_schema``)."""

    def __init__(self, db):
        self.db = db
        self._notices: list[tuple[str, str]] = []

    # -- the act's discipline --

    def _transact(self, body):
        self._notices = []
        try:
            result = body()
            for channel, payload in self._notices:
                self.db.execute(
                    "SELECT pg_notify(%s, %s)", (channel, payload))
            self.db.commit()
        except Exception:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the record
            raise
        finally:
            self._notices = []
        return result

    def _note(self, table: str, row_id: int, key: str) -> None:
        self._notices.append(
            (DOMAIN_CHANNEL, domain_payload(table, row_id, key)))

    def _note_claim(self, repo: str, number: int, worker: str,
                    action: str, at: float) -> None:
        self._notices.append(
            (claiming.CLAIMS_CHANNEL,
             claim_payload(repo, number, worker, action, at)))

    def _note_wake(self, wake_id: int, key: str) -> None:
        """A wake row's notice, on the wake surface's
        own channel (GR #1855): the row is the record,
        this notice is the wake — fired here, inside
        the occasioning write's transaction, delivered
        at its commit like every notice this side
        fires."""
        self._notices.append(
            (domainwake.WAKE_CHANNEL,
             domainwake.wake_payload(wake_id, key)))

    # -- the GitHub ingress --

    def github_webhook(self, event_name: str, payload: dict, *,
                       config: AdapterConfig | None = None,
                       observed_at: float = 0.0) -> list[str]:
        """One webhook delivery, written: the domain rows
        the delivery's facts state, in one transaction.
        Returns the writes performed, by name — the
        caller's record of what the delivery moved.
        Deliveries outside the written families, and
        facts a delivery does not carry, write nothing
        and name that in the return."""
        config = config or AdapterConfig()
        handler = {
            "issues": self._gh_issues,
            "issue_comment": self._gh_issue_comment,
            "pull_request": self._gh_pull_request,
            "pull_request_review_comment": self._gh_review_comment,
            "check_run": self._gh_check_run,
            "issue_dependencies": self._gh_issue_dependencies,
            "sub_issues": self._gh_sub_issues,
            "push": self._gh_push,
        }.get(event_name)
        if handler is None:
            return []
        return self._transact(lambda: handler(config, payload, observed_at))

    def _gh_repo_id(self, payload: dict) -> tuple[str, int]:
        full = str((payload.get("repository") or {}).get("full_name", ""))
        return full, ensure_repository(self.db, full)

    def _gh_issues(self, config, payload, observed_at) -> list[str]:
        action = str(payload.get("action", ""))
        if action == "deleted":
            return []  # the schema holds no deletion for
            # an issue; the delivery states none here
        repo, repo_id = self._gh_repo_id(payload)
        issue = payload["issue"]
        prior_labels: set[str] = set()
        prior_state: str | None = None
        standing = issue_id_for(self.db, repo_id,
                                int(issue["number"]))
        if standing is not None:
            row = self.db.execute(
                "SELECT state FROM issues WHERE id = %s",
                (standing,),
            ).fetchone()
            prior_state = str(row[0]) if row else None
            if action in ("opened", "labeled"):
                prior_labels = {
                    str(row[0]) for row in self.db.execute(
                        "SELECT label FROM issue_labels"
                        " WHERE issue_id = %s", (standing,)
                    ).fetchall()
                }
        issue_id = upsert_issue(self.db, repo_id, issue)
        writes = ["issue.upsert"]
        self._note("issues", issue_id, f"{repo}#{issue['number']}")
        writes.extend(self._gh_claims(config, "issues", payload, repo,
                                      repo_id, issue_id, observed_at))
        writes.extend(self._wake_blocker_card(
            action, issue, prior_labels, repo, issue_id))
        if prior_state == "open" and str(issue.get("state")) == "closed":
            # The close's transition, judged against the
            # row's standing state rather than the
            # delivery's action word, so every write
            # that lands the closed state — the close
            # delivery, an edit carrying it, the
            # population's catch-up through this same
            # handler — occasions the discharge once.
            writes.extend(self._discharge_wakes(
                issue_id, f"{repo}#{int(issue['number'])}",
                how="blocker-closed",
                surface=f"github issues {action}"))
        return writes

    def _discharge_wakes(self, blocker_id, blocker_ref, *,
                         how, surface, member_ids=None):
        """The wake surface's discharge class
        (GR #1890): a write that discharges a staged
        grouping's blocked-by lands its wake in this
        write's own transaction. The members read here
        are the open issues standing blocked by the
        discharged card under an open umbrella — a
        staged grouping in the draw's own form. The
        discharge is real in the record first: each
        such member's ``blocked_by`` clears in this
        same transaction (a satisfied relation does
        not stand — the claim derivation reads the
        column as the standing block, and a closed
        blocker blocks nothing on the board this
        record derives from). Then one wake per
        grouping, naming the umbrella as its subject
        and the discharged relation in its refs. A
        discharge with no staged grouping behind it
        — a loose card, a closed umbrella — lands no
        wake and clears nothing: the class is the
        grouping's, and the rest stands as it stood.
        A grouping already standing an undisposed
        discharge wake for this blocker lands no
        second: the discharge is one fact, however
        many writes carry it."""
        rows = self.db.execute(
            "SELECT m.id, u.id"
            " FROM issues m"
            " JOIN issues u ON u.id = m.parent_id"
            " WHERE m.blocked_by = %s AND m.state = 'open'"
            " AND u.state = 'open'"
            " ORDER BY u.id, m.id",
            (blocker_id,),
        ).fetchall()
        if member_ids is not None:
            wanted = {int(m) for m in member_ids}
            rows = [row for row in rows if int(row[0]) in wanted]
        if not rows:
            return []
        by_umbrella: dict[int, list[int]] = {}
        for member_id, umbrella_id in rows:
            by_umbrella.setdefault(int(umbrella_id), []).append(
                int(member_id))
        involved = {int(blocker_id)}
        involved.update(by_umbrella)
        for members in by_umbrella.values():
            involved.update(members)
        refs_by_id = {
            int(row[0]): f"{row[1]}#{int(row[2])}"
            for row in self.db.execute(
                "SELECT i.id, r.owner || '/' || r.name, i.number"
                " FROM issues i"
                " JOIN repositories r ON r.id = i.repository_id"
                " WHERE i.id = ANY(%s)",
                (sorted(involved),),
            ).fetchall()
        }
        writes = []
        for umbrella_id, members in sorted(by_umbrella.items()):
            umbrella_ref = refs_by_id[umbrella_id]
            member_refs = [refs_by_id[m] for m in members]
            for member_id in members:
                self.db.execute(
                    "UPDATE issues SET blocked_by = NULL"
                    " WHERE id = %s AND blocked_by = %s",
                    (member_id, blocker_id),
                )
                self._note("issues", member_id,
                           refs_by_id[member_id])
            standing = self.db.execute(
                "SELECT 1 FROM wake_entries"
                " WHERE kind = %s AND issue_id = %s"
                " AND disposition IS NULL"
                " AND refs->>'blocker_issue_id' = %s",
                (domainwake.KIND_GROUPING_DISCHARGED,
                 umbrella_id, str(int(blocker_id))),
            ).fetchone()
            if standing is not None:
                continue
            named = ", ".join(member_refs)
            if how == "blocker-closed":
                subject = (
                    f"{umbrella_ref} stands discharged: {named} "
                    f"stood blocked by {blocker_ref}, which closed")
            else:
                subject = (
                    f"{umbrella_ref} stands discharged: {named} "
                    f"stood blocked by {blocker_ref}, whose "
                    "relation was removed")
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_GROUPING_DISCHARGED,
                subject,
                issue_id=umbrella_id,
                refs={"repo": umbrella_ref.rsplit("#", 1)[0],
                      "number": int(umbrella_ref.rsplit("#", 1)[1]),
                      "umbrella_issue_id": umbrella_id,
                      "member_issue_ids": members,
                      "member_refs": member_refs,
                      "blocker_issue_id": int(blocker_id),
                      "blocker_ref": blocker_ref,
                      "discharged_by": how,
                      "surface": surface})
            self._note_wake(wake_id, umbrella_ref)
            writes.append("wake.grouping-discharged")
        return writes

    def _wake_blocker_card(self, action, issue, prior_labels,
                           repo, issue_id) -> list[str]:
        """The wake surface's blocker class, at the
        card's entry (GR #1855): a card entered carrying
        the board's priority vocabulary — at its
        opening, or at the labeling that adds the label
        to a card not already carrying it — lands its
        wake row in this write's transaction. A card
        already standing in the class enters nothing
        twice: the entry is the crossing, judged
        against the labels the row stood under before
        this delivery."""
        if action not in ("opened", "labeled"):
            return []
        labels_now = {
            str(label.get("name"))
            for label in issue.get("labels") or []
            if isinstance(label, dict) and label.get("name")
        }
        entered = [label for label in domainwake.PRIORITY_LABELS
                   if label in labels_now
                   and label not in prior_labels]
        if not entered:
            return []
        number = int(issue["number"])
        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_BLOCKER_CARD,
            f"{repo}#{number} entered carrying {entered[0]}",
            issue_id=issue_id,
            refs={"repo": repo, "number": number,
                  "title": str(issue.get("title", "")),
                  "labels": sorted(labels_now),
                  "entered_by": entered,
                  "surface": f"github issues {action}"})
        self._note_wake(wake_id, f"{repo}#{number}")
        return ["wake.blocker-card"]

    def _gh_issue_comment(self, config, payload, observed_at) -> list[str]:
        if str(payload.get("action", "")) not in ("created", "edited"):
            return []
        repo, repo_id = self._gh_repo_id(payload)
        issue = payload["issue"]
        issue_id = upsert_issue(self.db, repo_id, issue)
        writes = ["issue.upsert"]
        self._note("issues", issue_id, f"{repo}#{issue['number']}")
        writes.extend(self._gh_claims(config, "issue_comment", payload,
                                      repo, repo_id, issue_id, observed_at))
        return writes

    def _gh_review_comment(self, config, payload, observed_at) -> list[str]:
        # No domain write, as the module head states: a
        # review comment is not state, and its claim form
        # would stand against a pull request, whose claim
        # is the assignment act's terrain.
        return []

    def _gh_claims(self, config, event_name, payload, repo, repo_id,
                   issue_id, observed_at) -> list[str]:
        """The claim movements one delivery carries,
        judged by the standing derivation itself — the
        same events the journal path derives — and
        landed on the issue row's claim columns. A
        comment-form movement names its holder (the claim
        record's claimant where a record stands, else the
        comment's author); a label-form movement names
        none, and writes no claim, as the module head
        states."""
        try:
            derived = events_from_webhook(
                config, event_name, payload, observed_at=observed_at)
        except Exception:
            return []  # a delivery the derivation cannot
            # read states no claim; its state write stands
        writes: list[str] = []
        comment = payload.get("comment") or {}
        body = str(comment.get("body") or "")
        record = parse_claim(body) if body else None
        for event in derived:
            if event.type not in ("claim.taken", "claim.released"):
                continue
            author = str((event.refs or {}).get("author", ""))
            if not author:
                writes.append("claim.no_holder_named")
                continue
            holder = record.claimant if (
                event.type == "claim.taken" and record is not None
                and record.claimant) else author
            number = int((event.refs or {}).get("issue", 0))
            at = float(event.occurred_at or 0.0)
            if event.type == "claim.taken":
                writes.append(self._claim_take(
                    repo, issue_id, number, holder, at))
            else:
                writes.append(self._claim_release(
                    repo, issue_id, number, holder, at))
        return writes

    def _claim_take(self, repo, issue_id, number, holder, at) -> str:
        worker_id = ensure_worker(self.db, holder)
        stamp = _ts(at) if at else datetime.now(timezone.utc)
        changed = self.db.execute(
            "UPDATE issues SET claimed_by = %s, claimed_at = %s"
            " WHERE id = %s AND claimed_by IS NULL",
            (worker_id, stamp, issue_id),
        ).rowcount
        if changed:
            self._note("issues", issue_id, f"{repo}#{number}")
            self._note_claim(repo, number, holder, "taken", at)
            return "claim.taken"
        row = self.db.execute(
            "SELECT claimed_by FROM issues WHERE id = %s", (issue_id,)
        ).fetchone()
        if row is not None and int(row[0]) == worker_id:
            # The holder's own re-take refreshes its hold
            # (the standing derivation's rule).
            self.db.execute(
                "UPDATE issues SET claimed_at = %s WHERE id = %s",
                (stamp, issue_id),
            )
            self._note_claim(repo, number, holder, "taken", at)
            return "claim.taken"
        # A take against another's live hold changes zero
        # rows: the first live hold stands.
        return "claim.take_held_by_another"

    def _claim_release(self, repo, issue_id, number, holder, at) -> str:
        worker_id = ensure_worker(self.db, holder)
        changed = self.db.execute(
            "UPDATE issues SET claimed_by = NULL, claimed_at = NULL"
            " WHERE id = %s AND claimed_by = %s",
            (issue_id, worker_id),
        ).rowcount
        if changed:
            self._note("issues", issue_id, f"{repo}#{number}")
            self._note_claim(repo, number, holder, "released", at)
            return "claim.released"
        # A release by a worker who does not hold the
        # issue changes nothing.
        return "claim.release_not_holder"

    def _gh_pull_request(self, config, payload, observed_at) -> list[str]:
        repo, repo_id = self._gh_repo_id(payload)
        pr = payload["pull_request"]
        pr_id = upsert_pull_request(self.db, repo_id, pr)
        self._note("pull_requests", pr_id, f"{repo}#{pr['number']}")
        writes = ["pull_request.upsert"]
        if str(payload.get("action", "")) == "opened":
            writes.extend(self._wake_outside_pr(pr, repo, pr_id))
        return writes

    def _gh_check_run(self, config, payload, observed_at) -> list[str]:
        run = payload.get("check_run") or {}
        name = str(run.get("name", ""))
        if not name:
            return []
        repo, repo_id = self._gh_repo_id(payload)
        head_sha = str(run.get("head_sha") or "")
        fact = {name: {
            "state": str(run.get("status", "")),
            "conclusion": run.get("conclusion"),
            "updated_at": str(run.get("completed_at")
                              or run.get("started_at") or ""),
            # The run's own head, carried on the fact
            # (GR #1899): the verdict judges a row's
            # checks against the row's standing head,
            # and a fact that cannot name its head
            # cannot be told from another head's run.
            "head_sha": head_sha,
        }}
        # The targets are derived from the delivery's
        # own facts, in two forms (GR #1852): the
        # delivery's named targets, and the standing
        # rows in this repository whose head is the
        # run's own head_sha. The named form is
        # GitHub's association, computed against the
        # PRs standing open — it ends at a PR's close,
        # so a carriage keyed on it alone freezes at
        # the merge instant (PR #1824's row: eight runs
        # standing queued forever, their completions
        # arriving named to no one). The head form
        # survives the merge: the run's head_sha is the
        # fact every delivery carries, and the row
        # carries its head — so a run settling after
        # its PR merged lands its fact on the row it
        # belongs to, in the delivery's own transaction,
        # with no outbound read and no poll. A delivery
        # deriving no target writes nothing, as before.
        targets: dict[int, int] = {}
        for target in run.get("pull_requests") or []:
            number = target.get("number")
            if number is not None:
                targets[int(number)] = ensure_pull_request(
                    self.db, repo_id, int(number))
        if head_sha:
            for pr_id, number in self.db.execute(
                    "SELECT id, number FROM pull_requests"
                    " WHERE repository_id = %s AND head = %s",
                    (repo_id, head_sha)).fetchall():
                targets.setdefault(int(number), int(pr_id))
        writes = []
        for number in sorted(targets):
            pr_id = targets[number]
            self.db.execute(
                "UPDATE pull_requests SET checks = checks || %s::jsonb"
                " WHERE id = %s",
                (json.dumps(fact), pr_id),
            )
            self._note("pull_requests", pr_id, f"{repo}#{number}")
            writes.append("pull_request.checks")
        return writes

    def _wake_outside_pr(self, pr, repo, pr_id) -> list[str]:
        """The wake surface's outside class (GR #1855):
        a pull request opened by an out-of-house
        worker lands its wake row in the opening's
        transaction. The judgment is the delivery's
        own facts: the house's seats open from
        ``seat/`` branches in the base repository, and
        an opening standing outside that form — another
        branch, another repository — is an outside
        surface's work, whose observation starts at
        its entry. The row's refs carry the author,
        the branch, and the head repository the
        delivery stated, for main's read."""
        head = pr.get("head") or {}
        branch = str(head.get("ref") or "")
        head_repo = str((head.get("repo") or {}).get("full_name") or "")
        if branch.startswith("seat/") and head_repo == repo:
            return []
        author = str((pr.get("user") or {}).get("login") or "")
        number = int(pr["number"])
        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_OUTSIDE_PR,
            f"{repo}#{number} opened by {author or 'an unnamed author'}"
            f" from {branch or 'an unnamed branch'}"
            " — outside the house's seats",
            pull_request_id=pr_id,
            refs={"repo": repo, "number": number,
                  "title": str(pr.get("title", "")),
                  "author": author, "branch": branch,
                  "head_repo": head_repo,
                  "surface": "github pull_request opened"})
        self._note_wake(wake_id, f"{repo}#{number}")
        return ["wake.outside-pr"]

    def _gh_issue_dependencies(self, config, payload,
                               observed_at) -> list[str]:
        action = str(payload.get("action", ""))
        if action not in ("blocked_by_added", "blocked_by_removed"):
            return []
        repo, repo_id = self._gh_repo_id(payload)
        blocked = payload.get("blocked_issue") or {}
        blocking = payload.get("blocking_issue") or {}
        if not blocked.get("number") or not blocking.get("number"):
            return []
        blocked_id = upsert_issue(self.db, repo_id, blocked,
                                  with_labels=False)
        blocking_repo = payload.get("blocking_issue_repo") or {}
        blocking_full = str(blocking_repo.get("full_name") or repo)
        blocking_repo_id = (repo_id if blocking_full == repo
                            else ensure_repository(self.db, blocking_full))
        blocking_id = upsert_issue(self.db, blocking_repo_id, blocking,
                                   with_labels=False)
        if action == "blocked_by_added":
            self.db.execute(
                "UPDATE issues SET blocked_by = %s WHERE id = %s",
                (blocking_id, blocked_id),
            )
            writes = ["issue.blocked_by"]
            # The wake surface's blocker class, in the
            # native form (GR #1855): a blocked-by
            # entered against standing work is the
            # filing's naming of the wait, and it lands
            # its wake row in this write's transaction.
            blocked_ref = f"{repo}#{blocked['number']}"
            blocking_ref = f"{blocking_full}#{blocking['number']}"
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_BLOCKER_CARD,
                f"{blocked_ref} stands blocked by {blocking_ref}"
                " — entered",
                issue_id=blocked_id,
                refs={"repo": repo,
                      "number": int(blocked["number"]),
                      "blocked_by_repo": blocking_full,
                      "blocked_by_number": int(blocking["number"]),
                      "surface": "github issue_dependencies"
                                 " blocked_by_added"})
            self._note_wake(wake_id, blocked_ref)
            writes.append("wake.blocker-card")
        else:
            # The relation's removal is the discharge
            # in its own form (GR #1890): where the
            # blocked card stands as a staged grouping's
            # member, the discharge act clears it and
            # lands the grouping's wake in this same
            # transaction; the standing clear below then
            # covers every other card the relation named.
            writes = self._discharge_wakes(
                blocking_id,
                f"{blocking_full}#{int(blocking['number'])}",
                how="relation-removed",
                surface="github issue_dependencies"
                        " blocked_by_removed",
                member_ids=(blocked_id,))
            self.db.execute(
                "UPDATE issues SET blocked_by = NULL"
                " WHERE id = %s AND blocked_by = %s",
                (blocked_id, blocking_id),
            )
            writes.append("issue.blocked_by_cleared")
        self._note("issues", blocked_id, f"{repo}#{blocked['number']}")
        return writes

    def _gh_sub_issues(self, config, payload, observed_at) -> list[str]:
        action = str(payload.get("action", ""))
        if action not in ("parent_issue_added", "parent_issue_removed",
                          "sub_issue_added", "sub_issue_removed"):
            return []
        repo, repo_id = self._gh_repo_id(payload)
        sub = payload.get("sub_issue") or {}
        parent = payload.get("parent_issue") or {}
        if not sub.get("number") or not parent.get("number"):
            return []
        parent_repo = payload.get("parent_issue_repo") or {}
        parent_full = str(parent_repo.get("full_name") or repo)
        parent_repo_id = (repo_id if parent_full == repo
                          else ensure_repository(self.db, parent_full))
        parent_id = upsert_issue(self.db, parent_repo_id, parent,
                                 with_labels=False)
        sub_id = upsert_issue(self.db, repo_id, sub, with_labels=False)
        if action in ("parent_issue_added", "sub_issue_added"):
            self.db.execute(
                "UPDATE issues SET parent_id = %s WHERE id = %s",
                (parent_id, sub_id),
            )
            writes = ["issue.parent"]
        else:
            self.db.execute(
                "UPDATE issues SET parent_id = NULL"
                " WHERE id = %s AND parent_id = %s",
                (sub_id, parent_id),
            )
            writes = ["issue.parent_cleared"]
        self._note("issues", sub_id, f"{repo}#{sub['number']}")
        return writes

    def _gh_push(self, config, payload, observed_at) -> list[str]:
        """A push delivery's design documents (GR #1883):
        the standing trigger for the documents' currency.
        The delivery names the documents it moved (the
        paths and the head — a push payload carries no
        file body, for any file); their new forms ride
        the payload under ``documents``, read by the
        serve through the house's standing GitHub access
        in the delivery's own handling, and land here
        through the documents writer in this delivery's
        transaction. A moved document handed no form is a
        refusal in plain words — a sha never lands
        without the body it names — and the transaction
        rolls the whole delivery back with it. A removed
        document's row leaves the table, the read's
        absent form. A push moving no design document,
        or to a ref other than the default branch, writes
        nothing."""
        landed, removed = design_paths_changed(payload)
        if not landed and not removed:
            return []
        repo, repo_id = self._gh_repo_id(payload)
        handed = payload.get("documents") or {}
        writes: list[str] = []
        for path in landed:
            form = handed.get(path)
            if isinstance(form, dict) and form.get("removed"):
                # The serve's read answered the platform's
                # positive absence for a path the delivery
                # named as moved — the document does not
                # stand at the pushed head, so its row's
                # removal is the write this path carries.
                removed = [*removed, path]
                continue
            if not isinstance(form, dict) or "body" not in form:
                raise ValueError(
                    f"the push to {repo} moved {path} but handed "
                    "no form for it — the document's new text is "
                    "the write's whole content, and a sha never "
                    "lands without the body it names")
            doc_id = upsert_repo_document(
                self.db, repo_id, path, str(form["body"]),
                sha=str(form.get("sha") or ""))
            self._note("repo_documents", doc_id, f"{repo}:{path}")
            writes.append("document.upsert")
        for path in removed:
            removed_id = remove_repo_document(self.db, repo_id, path)
            if removed_id is not None:
                self._note("repo_documents", removed_id,
                           f"{repo}:{path}")
                writes.append("document.removed")
        return writes

    # -- the per-surface writers --

    def worker_event(self, event) -> list[str]:
        """One lifecycle event from a surface's
        derivation (the Monitor's, the Adapter's, the
        runtime adapter's — reported or observed, the one
        vocabulary), written: the worker's row, its Job,
        its flag stops. Returns the writes performed."""
        handler = {
            "worker.started": self._worker_started,
            "worker.finished": self._worker_closed,
            "worker.departed": self._worker_closed,
            "worker.died": self._worker_closed,
            "worker.flag_stopped": self._worker_flag_stopped,
            "worker.flag_cleared": self._worker_flag_cleared,
        }.get(_field(event, "type"))
        if handler is None:
            return []
        return self._transact(lambda: handler(event))

    def _worker_issue(self, event) -> int | None:
        """The domain issue one worker event names, or
        None: the refs' issue_ref ("Repo#N", or "#N"
        under the event's repo), resolved to the row the
        GitHub ingress wrote. An untracked issue resolves
        to nothing — the Job's item is a foreign key, not
        a string."""
        refs = _field(event, "refs") or {}
        ref = str(refs.get("issue_ref") or "")
        repo = str(_field(event, "repo") or "")
        number = 0
        if "#" in ref:
            head, _, tail = ref.rpartition("#")
            if head:
                repo = head
            if tail.isdigit():
                number = int(tail)
        elif ref.isdigit():
            number = int(ref)
        if not number and isinstance(refs.get("issue"), int):
            number = int(refs["issue"])
        if not repo or not number:
            return None
        repo_id = ensure_repository(self.db, repo)
        return issue_id_for(self.db, repo_id, number)

    def _parent_id(self, event, name: str) -> int | None:
        """The worker's parent, as one event states it: the
        refs' parent reference first — the explicit
        statement, joined by name (and minted where it
        stands nowhere, as the wrapper's word) — and where
        the event names none, the desk derived from its
        sub_contact (:meth:`_desk_parent_id`). Neither
        stands, no parent: the worker lands as its own
        root, as it landed before the derivation stood."""
        refs = _field(event, "refs") or {}
        parent = str(refs.get("parent") or "")
        if parent and parent != name:
            return ensure_worker(self.db, parent)
        return self._desk_parent_id(event, name)

    def _desk_parent_id(self, event, name: str) -> int | None:
        """The worker's desk root, derived from the event's
        own ``sub_contact`` where the event names no parent
        of its own (GR #1817): the fold's derivation
        (``statefold.desk_for`` — the event's sub_contact
        first, a stamp in a retired name read as the
        standing name through ``desk_name``) carried into
        the writer, so one derivation judges both layers.
        The flat emission form carries no parent field;
        every publication carries its desk, and the desk
        join must not depend on the field one standing
        form cannot carry.

        The join is to a row already standing under the
        canonicalized name, and to no other: the derivation
        mints no root and guesses no parent. A sub_contact
        naming no standing row — a serve-stamped publisher
        identity with no root under it, a desk with no
        root yet — derives nothing, and the worker lands
        parentless as it landed before this cure, the gap
        standing named on GR #1817's face."""
        desk = desk_name(str(_field(event, "sub_contact") or ""))
        if not desk or desk == name:
            return None
        row = self.db.execute(
            "SELECT id FROM workers WHERE name = %s ORDER BY id LIMIT 1",
            (desk,),
        ).fetchone()
        return int(row[0]) if row is not None else None

    def _worker_started(self, event) -> list[str]:
        name = str(_field(event, "worker") or "")
        if not name:
            return []
        refs = _field(event, "refs") or {}
        parent_id = self._parent_id(event, name)
        row = self.db.execute(
            "SELECT id FROM workers WHERE name = %s ORDER BY id LIMIT 1",
            (name,),
        ).fetchone()
        item = str(refs.get("issue_ref") or _field(event, "label") or "")
        if row is None:
            worker_id = int(self.db.execute(
                "INSERT INTO workers (name, standing, current_item, parent_id)"
                " VALUES (%s, 'open', %s, %s) RETURNING id",
                (name, item or None, parent_id),
            ).fetchone()[0])
        else:
            worker_id = int(row[0])
            self.db.execute(
                "UPDATE workers SET standing = 'open', current_item = %s,"
                " parent_id = COALESCE(parent_id, %s) WHERE id = %s",
                (item or None, parent_id, worker_id),
            )
        writes = ["worker.opened"]
        self._note("workers", worker_id, name)
        issue_id = self._worker_issue(event)
        if issue_id is not None:
            started = _ts(float(_field(event, "occurred_at") or 0.0))
            standing = self.db.execute(
                "SELECT id FROM work_records WHERE worker_id = %s"
                " AND issue_id = %s AND started_at = %s",
                (worker_id, issue_id, started),
            ).fetchone()
            if standing is None:
                job_id = int(self.db.execute(
                    "INSERT INTO work_records"
                    " (worker_id, issue_id, desk, door, started_at)"
                    " VALUES (%s, %s, %s, %s, %s) RETURNING id",
                    (worker_id, issue_id,
                     str(_field(event, "sub_contact") or ""),
                     str(_field(event, "door") or ""), started),
                ).fetchone()[0])
                self._note("work_records", job_id, name)
                writes.append("work_record.opened")
        return writes

    def _worker_closed(self, event) -> list[str]:
        name = str(_field(event, "worker") or "")
        if not name:
            return []
        worker_id = ensure_worker(self.db, name)
        self.db.execute(
            "UPDATE workers SET standing = 'finished', current_item = NULL,"
            " parent_id = COALESCE(parent_id, %s) WHERE id = %s",
            (self._parent_id(event, name), worker_id),
        )
        writes = ["worker.finished"]
        self._note("workers", worker_id, name)
        refs = _field(event, "refs") or {}
        kind = str(_field(event, "type"))
        outcome = {"worker.finished": "finished",
                   "worker.departed": "departed",
                   "worker.died": "died"}[kind]
        at = float(_field(event, "occurred_at") or 0.0)
        writes.extend(self._close_job(
            worker_id, name, self._worker_issue(event), outcome, at,
            str(refs.get("proof_ref") or "")))
        writes.extend(self._claims_cleared_at_close(worker_id, name, at))
        if kind == "worker.died":
            # The wake surface's stopped class (GR
            # #1855): a reported death lands the died
            # standing here, and its wake row lands in
            # the same transaction.
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_WORKER_STOPPED,
                f"{name} stands died",
                worker_id=worker_id,
                refs={"form": "reported",
                      "door": str(_field(event, "door") or "")})
            self._note_wake(wake_id, name)
            writes.append("wake.worker-stopped")
        return writes

    def _close_job(self, worker_id, name, issue_id, outcome, at,
                   proof) -> list[str]:
        """The closing worker's open Job, closed in the
        close's own act: the latest open Job — the one
        the event's issue names, where it names a tracked
        one — stamped with the moment and the outcome
        together, as the schema's CHECK requires, the
        proof riding the row."""
        query = (
            "SELECT id FROM work_records WHERE worker_id = %s"
            " AND finished_at IS NULL"
        )
        params: list = [worker_id]
        if issue_id is not None:
            query += " AND issue_id = %s"
            params.append(issue_id)
        query += " ORDER BY started_at DESC LIMIT 1"
        job = self.db.execute(query, params).fetchone()
        if job is None:
            return []
        self.db.execute(
            "UPDATE work_records SET finished_at = %s, outcome = %s,"
            " proof = %s WHERE id = %s",
            (_ts(at), outcome, proof, int(job[0])),
        )
        self._note("work_records", int(job[0]), name)
        return ["work_record.closed"]

    def worker_exit(self, name: str, *, died: bool,
                    exit_state: str = "", at: float = 0.0) -> list[str]:
        """The launcher's terminal write for a worker the
        house called as a process (GR #1822,
        ``domainlaunch``): the exit the launcher observed,
        written through this side so the notice and the
        twins stand as they do for every write.

        A clean finish writes the close the finish events
        write — the standing finished, the open Job
        closed as finished, the claims cleared in the
        act. Any other exit writes the death as its own
        standing: the row stands ``died`` with the exit
        state on it — never dissolved as a finish, never
        counted among the standing — its open Job closed
        as died with the exit state as its proof, its
        claims cleared in the same act, so the death
        stands in the record for the noticing and the
        revival rule to read in the act. A death stating
        no exit state is refused in plain words: the
        state is the write's whole content."""
        name = str(name or "")
        if not name:
            return []
        if died and not str(exit_state).strip():
            raise ValueError(
                "a death write states its exit state — the "
                "state is the write's whole content, and a "
                "death without it records nothing true")

        def act() -> list[str]:
            worker_id = ensure_worker(self.db, name)
            stamp = at or time.time()
            if not died:
                self.db.execute(
                    "UPDATE workers SET standing = 'finished',"
                    " current_item = NULL WHERE id = %s",
                    (worker_id,),
                )
                writes = ["worker.finished"]
                self._note("workers", worker_id, name)
                writes.extend(self._close_job(
                    worker_id, name, None, "finished", stamp, ""))
            else:
                self.db.execute(
                    "UPDATE workers SET standing = 'died',"
                    " exit_state = %s, current_item = NULL"
                    " WHERE id = %s",
                    (str(exit_state), worker_id),
                )
                writes = ["worker.died_unexpectedly"]
                self._note("workers", worker_id, name)
                writes.extend(self._close_job(
                    worker_id, name, None, "died", stamp,
                    str(exit_state)))
                # The wake surface's stopped class (GR
                # #1855): the death's wake row lands in
                # the death write's own transaction.
                wake_id = domainwake.record_wake(
                    self.db, domainwake.KIND_WORKER_STOPPED,
                    f"{name} stands died ({exit_state})",
                    worker_id=worker_id,
                    refs={"form": "launcher",
                          "exit_state": str(exit_state)})
                self._note_wake(wake_id, name)
                writes.append("wake.worker-stopped")
            writes.extend(
                self._claims_cleared_at_close(worker_id, name, stamp))
            return writes

        return self._transact(act)

    def _claims_cleared_at_close(self, worker_id, name, at) -> list[str]:
        """The claims a closing worker holds, cleared in
        the finish's own act (GR #1823): the finish is the
        last moment the hold's truth is the worker's own
        to state, so the clear rides the finish's
        transaction rather than waiting for a later pass
        over state the finish may never have written —
        the stale claims of GR #1822's audit stood because
        no finish path touched the claim pair. Each held
        row's pair clears, its declaim carried on the
        claims channel in the channel's standing form,
        exactly as the holder's own release carries it;
        the issues twin records the clear as it records
        every claim movement. A worker holding nothing
        writes nothing extra."""
        held = self.db.execute(
            "SELECT i.id, i.number, r.owner, r.name FROM issues i"
            " JOIN repositories r ON r.id = i.repository_id"
            " WHERE i.claimed_by = %s ORDER BY i.id",
            (worker_id,),
        ).fetchall()
        writes: list[str] = []
        for issue_id, number, owner, repo_name in held:
            repo = f"{owner}/{repo_name}"
            changed = self.db.execute(
                "UPDATE issues SET claimed_by = NULL, claimed_at = NULL"
                " WHERE id = %s AND claimed_by = %s",
                (int(issue_id), worker_id),
            ).rowcount
            if changed:
                self._note("issues", int(issue_id), f"{repo}#{number}")
                self._note_claim(repo, int(number), name, "released", at)
                writes.append("claim.released")
        return writes

    def _worker_flag_stopped(self, event) -> list[str]:
        name = str(_field(event, "worker") or "")
        refs = _field(event, "refs") or {}
        if not name or not refs.get("species"):
            return []
        worker_id = ensure_worker(self.db, name)
        stopped = _ts(float(_field(event, "occurred_at") or 0.0))
        standing = self.db.execute(
            "SELECT id FROM flag_stops WHERE worker_id = %s"
            " AND species = %s AND stopped_at = %s",
            (worker_id, str(refs["species"]), stopped),
        ).fetchone()
        if standing is not None:
            return []
        stop_id = int(self.db.execute(
            "INSERT INTO flag_stops (worker_id, species, act, tree, stopped_at)"
            " VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (worker_id, str(refs["species"]),
             str(refs.get("act_blocked") or ""),
             str(refs.get("tree") or ""), stopped),
        ).fetchone()[0])
        self._note("flag_stops", stop_id, name)
        # The wake surface's stopped class (GR #1855):
        # the stop's wake row lands in the stop's own
        # transaction — a seat stopped on a flag never
        # waits in silence.
        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_WORKER_STOPPED,
            f"{name} stands stopped on a flag"
            f" ({refs['species']})",
            worker_id=worker_id,
            refs={"form": "flag-stop",
                  "species": str(refs["species"]),
                  "act": str(refs.get("act_blocked") or ""),
                  "tree": str(refs.get("tree") or ""),
                  "flag_stop_id": stop_id})
        self._note_wake(wake_id, name)
        return ["flag_stop.written", "wake.worker-stopped"]

    def _worker_flag_cleared(self, event) -> list[str]:
        name = str(_field(event, "worker") or "")
        if not name:
            return []
        worker_id = ensure_worker(self.db, name)
        changed = self.db.execute(
            "UPDATE flag_stops SET cleared_at = %s"
            " WHERE id = (SELECT id FROM flag_stops WHERE worker_id = %s"
            " AND cleared_at IS NULL ORDER BY stopped_at DESC LIMIT 1)",
            (_ts(float(_field(event, "occurred_at") or 0.0)), worker_id),
        ).rowcount
        if changed:
            return ["flag_stop.cleared"]
        return []

    # -- the Resource Monitor's writers --

    def resource_transition(self, queue: str, record: dict, kind: str,
                            *, reason: str = "") -> list[str]:
        """One resource queue lifecycle transition (the
        queue system's own carriage facts, GR #1726),
        written as its ``resource_queue`` row. ``kind``
        is the carriage's word: queued, started, finished,
        failed, refused. Returns the writes performed."""
        if queue not in RESOURCE_QUEUES:
            raise ValueError(
                f"unknown resource queue {queue!r} — the schema stands "
                f"the design's two: {', '.join(RESOURCE_QUEUES)}")
        handler = {
            "queued": self._resource_queued,
            "started": self._resource_started,
            "finished": self._resource_finished,
            "failed": self._resource_failed,
            "refused": self._resource_refused,
        }.get(kind)
        if handler is None:
            raise ValueError(
                f"unknown transition {kind!r} — the carriage's words "
                "are queued, started, finished, failed, refused")
        return self._transact(lambda: handler(queue, record, reason))

    def _resource_worker_issue(self, record) -> tuple[int | None, int | None]:
        worker_id = None
        if record.get("submitted_by"):
            worker_id = ensure_worker(self.db, str(record["submitted_by"]))
        issue_id = None
        ref = str(record.get("issue") or "")
        if "#" in ref:
            head, _, tail = ref.rpartition("#")
            if head and tail.isdigit():
                repo_id = ensure_repository(self.db, head)
                issue_id = issue_id_for(self.db, repo_id, int(tail))
        return worker_id, issue_id

    def _resource_key(self, queue, record) -> tuple:
        return (queue, str(record.get("class", "")),
                str(record.get("submitted_by", "")))

    def _resource_queued(self, queue, record, reason) -> list[str]:
        worker_id, issue_id = self._resource_worker_issue(record)
        queued_at = _stamp(record.get("submitted_at")) \
            or datetime.now(timezone.utc)
        _, kind, _ = self._resource_key(queue, record)
        standing = self.db.execute(
            "SELECT id FROM resource_queue WHERE queue = %s AND kind = %s"
            " AND worker_id IS NOT DISTINCT FROM %s AND queued_at = %s",
            (queue, kind, worker_id, queued_at),
        ).fetchone()
        if standing is not None:
            return []
        row_id = int(self.db.execute(
            "INSERT INTO resource_queue"
            " (queue, kind, state, worker_id, issue_id, queued_at)"
            " VALUES (%s, %s, 'queued', %s, %s, %s) RETURNING id",
            (queue, kind, worker_id, issue_id, queued_at),
        ).fetchone()[0])
        self._note("resource_queue", row_id, f"{queue}:{kind}")
        return ["resource.queued"]

    def _resource_standing(self, queue, record) -> int | None:
        """The standing non-terminal row a following
        transition acts on, by the carriage's natural key
        (queue, class, submitter), latest first."""
        _, kind, by = self._resource_key(queue, record)
        worker_id = ensure_worker(self.db, by) if by else None
        row = self.db.execute(
            "SELECT id FROM resource_queue WHERE queue = %s AND kind = %s"
            " AND worker_id IS NOT DISTINCT FROM %s"
            " AND state IN ('queued', 'started')"
            " ORDER BY queued_at DESC LIMIT 1",
            (queue, kind, worker_id),
        ).fetchone()
        return int(row[0]) if row is not None else None

    def _resource_started(self, queue, record, reason) -> list[str]:
        row_id = self._resource_standing(queue, record)
        if row_id is None:
            return ["resource.no_standing_row"]
        self.db.execute(
            "UPDATE resource_queue SET state = 'started', started_at = %s"
            " WHERE id = %s",
            (_stamp(record.get("started_at")) or datetime.now(timezone.utc),
             row_id),
        )
        _, kind, _ = self._resource_key(queue, record)
        self._note("resource_queue", row_id, f"{queue}:{kind}")
        return ["resource.started"]

    def _resource_finished(self, queue, record, reason) -> list[str]:
        row_id = self._resource_standing(queue, record)
        if row_id is None:
            return ["resource.no_standing_row"]
        finished = _stamp(record.get("finished_at_epoch")) \
            or _stamp(record.get("finished_at")) \
            or datetime.now(timezone.utc)
        self.db.execute(
            "UPDATE resource_queue SET state = 'finished', finished_at = %s"
            " WHERE id = %s",
            (finished, row_id),
        )
        _, kind, _ = self._resource_key(queue, record)
        self._note("resource_queue", row_id, f"{queue}:{kind}")
        return ["resource.finished"]

    def _resource_failed(self, queue, record, reason) -> list[str]:
        row_id = self._resource_standing(queue, record)
        if row_id is None:
            return ["resource.no_standing_row"]
        finished = _stamp(record.get("finished_at_epoch")) \
            or _stamp(record.get("finished_at")) \
            or datetime.now(timezone.utc)
        self.db.execute(
            "UPDATE resource_queue SET state = 'failed', finished_at = %s,"
            " error = %s WHERE id = %s",
            (finished, reason or str(record.get("reason") or "failed"),
             row_id),
        )
        _, kind, _ = self._resource_key(queue, record)
        self._note("resource_queue", row_id, f"{queue}:{kind}")
        return ["resource.failed"]

    def _resource_refused(self, queue, record, reason) -> list[str]:
        worker_id, issue_id = self._resource_worker_issue(record)
        _, kind, _ = self._resource_key(queue, record)
        row_id = int(self.db.execute(
            "INSERT INTO resource_queue"
            " (queue, kind, state, worker_id, issue_id, error)"
            " VALUES (%s, %s, 'refused', %s, %s, %s) RETURNING id",
            (queue, kind, worker_id, issue_id,
             reason or str(record.get("reason") or "")),
        ).fetchone()[0])
        self._note("resource_queue", row_id, f"{queue}:{kind}")
        return ["resource.refused"]

    def worktree_movement(self, change) -> list[str]:
        """One worktree pool movement (GR #1731's
        PoolChange, or a dict of its shape), written as
        its ``worktree_queue`` row. Returns the writes
        performed."""
        action = _field(change, "action")
        handler = {
            "prepared": self._worktree_prepared,
            "assigned": self._worktree_assigned,
            "released": self._worktree_retired,
            "quarantined": self._worktree_retired,
        }.get(str(action))
        if handler is None:
            return []
        return self._transact(lambda: handler(change))

    # -- trigger firings: the receipts rule's home (GR #1769) --------

    def trigger_firing(self, name: str, outcome: str, detail: str = "",
                       at: float | None = None) -> list[str]:
        """One named producer's firing, recorded in the
        receipts rule's form (GR #1565's rule, carried onto
        this layer): only a failed firing leaves a row — a
        firing that completed its act stamps its trigger's
        ``last_success_at`` and nothing else stands. This
        is the trigfire adoption's writer (GR #1728's
        deployment remainder, completed at GR #1769's
        cutover): the deployment-local producers keep
        firing through trigfire.py's drain, and a serve
        standing on this layer lands their outcomes here.
        A ``refused`` or ``failed`` outcome is a failed
        firing; ``delivered``, ``quiet`` and ``latched``
        completed theirs. An outcome outside that set is
        itself recorded as a failure, never read as a
        success."""
        name = str(name or "").strip()
        if not name:
            return []

        def act() -> list[str]:
            stamp = _ts(float(at)) if at else datetime.now(timezone.utc)
            row = self.db.execute(
                "SELECT id FROM triggers WHERE name = %s", (name,),
            ).fetchone()
            if row is None:
                trigger_id = int(self.db.execute(
                    "INSERT INTO triggers (name) VALUES (%s) RETURNING id",
                    (name,),
                ).fetchone()[0])
            else:
                trigger_id = int(row[0])
            if str(outcome) in ("delivered", "quiet", "latched"):
                self.db.execute(
                    "UPDATE triggers SET last_success_at = %s WHERE id = %s",
                    (stamp, trigger_id),
                )
                self._note("triggers", trigger_id, name)
                return ["trigger.stamped"]
            if str(outcome) in ("refused", "failed"):
                error = str(detail or outcome)
            else:
                error = (f"the firing's outcome {outcome!r} is not one "
                         "the receipts rule knows — recorded as a failure")
            fire_id = int(self.db.execute(
                "INSERT INTO trigger_fires (trigger_id, fired_at, error)"
                " VALUES (%s, %s, %s) RETURNING id",
                (trigger_id, stamp, error),
            ).fetchone()[0])
            self._note("trigger_fires", fire_id, name)
            return ["trigger.fire_recorded"]

        return self._transact(act)

    def _worktree_row(self, path: str, states: tuple[str, ...]) -> int | None:
        marks = ", ".join(["%s"] * len(states))
        row = self.db.execute(
            f"SELECT id FROM worktree_queue WHERE path = %s"
            f" AND state IN ({marks}) ORDER BY prepped_at DESC LIMIT 1",
            (path, *states),
        ).fetchone()
        return int(row[0]) if row is not None else None

    def _worktree_prepared(self, change) -> list[str]:
        path = str(_field(change, "path") or "")
        repo = str(_field(change, "repo") or "")
        if not path or not repo:
            return []
        if self._worktree_row(path, ("prepped",)) is not None:
            return []
        repo_id = ensure_repository(self.db, repo)
        base = str(_field(change, "base") or "")
        at = _field(change, "at")
        row_id = int(self.db.execute(
            "INSERT INTO worktree_queue"
            " (name, path, repository_id, preparation, state, prepped_at)"
            " VALUES (%s, %s, %s, %s, 'prepped', %s) RETURNING id",
            (path.rstrip("/").rsplit("/", 1)[-1], path, repo_id,
             f"clean tree at {base}" if base else "clean tree at the base",
             _ts(float(at)) if at else datetime.now(timezone.utc)),
        ).fetchone()[0])
        self._note("worktree_queue", row_id, path)
        return ["worktree.prepared"]

    def _worktree_assigned(self, change) -> list[str]:
        path = str(_field(change, "path") or "")
        if not path:
            return []
        row_id = self._worktree_row(path, ("prepped",))
        if row_id is None:
            return ["worktree.no_prepped_row"]
        at = _field(change, "at")
        self.db.execute(
            "UPDATE worktree_queue SET state = 'taken', taken_at = %s"
            " WHERE id = %s",
            (_ts(float(at)) if at else datetime.now(timezone.utc), row_id),
        )
        worker = str(_field(change, "worker") or "")
        if worker:
            job = self.db.execute(
                "SELECT wr.id FROM work_records wr"
                " JOIN workers w ON w.id = wr.worker_id"
                " WHERE w.name = %s AND wr.finished_at IS NULL"
                " ORDER BY wr.started_at DESC LIMIT 1",
                (worker,),
            ).fetchone()
            if job is not None:
                self.db.execute(
                    "UPDATE worktree_queue SET job_id = %s WHERE id = %s",
                    (int(job[0]), row_id),
                )
        self._note("worktree_queue", row_id, path)
        return ["worktree.taken"]

    def _worktree_retired(self, change) -> list[str]:
        path = str(_field(change, "path") or "")
        if not path:
            return []
        row_id = self._worktree_row(path, ("prepped", "taken"))
        if row_id is None:
            return []
        self.db.execute(
            "UPDATE worktree_queue SET state = 'spent' WHERE id = %s",
            (row_id,),
        )
        self._note("worktree_queue", row_id, path)
        return ["worktree.spent"]


def _field(event, name: str):
    """One field of an envelope event, in either of its
    standings: the Event object's attribute, or the
    envelope dict's key."""
    if isinstance(event, dict):
        return event.get(name)
    return getattr(event, name, None)


__all__ = [
    "DESIGN_DOCUMENTS",
    "DOMAIN_CHANNEL",
    "RESOURCE_QUEUES",
    "DomainWriter",
    "claim_payload",
    "design_paths_changed",
    "domain_payload",
    "ensure_pull_request",
    "ensure_repository",
    "ensure_worker",
    "issue_id_for",
    "remove_repo_document",
    "upsert_issue",
    "upsert_pull_request",
    "upsert_repo_document",
]
