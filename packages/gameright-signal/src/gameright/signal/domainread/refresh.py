from __future__ import annotations
import re
import uuid
from ..domainschema import contention
from .notify import CHANNEL, NOTIFIED_TABLES
from .panels import PANELS, READ_ACTS, READ_STATEMENTS, _PANEL_VIEWS


#: The read layer's own standing record (GR #2210),
#: in the schema record's form (GR #2048): one row,
#: written by the apply itself as its last act — the
#: fingerprint of the statements the database last
#: took, their count, and the moment. The table is
#: the read layer's own (the schema's record names
#: the schema's statements, not this layer's), and
#: the apply stands it before it reads it.
_READ_LAYER_STANDINGS = """CREATE TABLE IF NOT EXISTS read_layer_standings (
    id INTEGER PRIMARY KEY,
    statements_hash TEXT NOT NULL,
    statements INTEGER NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
)"""


_READ_LAYER_STANDING_WRITE = (
    "INSERT INTO read_layer_standings"
    " (id, statements_hash, statements, applied_at)"
    " VALUES (1, %s, %s, clock_timestamp())"
    " ON CONFLICT (id) DO UPDATE SET"
    " statements_hash = EXCLUDED.statements_hash,"
    " statements = EXCLUDED.statements,"
    " applied_at = EXCLUDED.applied_at"
)


#: The apply's lock-wait bound (GR #2210, the second
#: diagnosis), in the schema apply's form and for its
#: reasons: every lock wait this apply stands in — a
#: changed view's replacement above all — is bounded
#: at a minute, set on the session at the apply's
#: opening and restored at its close. A wait past the
#: bound names a standing holder, not a slow
#: statement: the statement aborts, the refusal lands
#: the holder's record and the apply fails naming it
#: (GR #2867, the schema's contention helper), and
#: the deployment's next cycle retries — and no
#: backend can strand the layer's locks past its own
#: client's death.
_LOCK_WAIT_BOUND = "SET lock_timeout = '60s'"

_LOCK_WAIT_RESTORE = "SET lock_timeout = '0'"


def read_layer_fingerprint() -> str:
    """The read layer's fingerprint: a hash of the
    statements this build would apply, in their
    standing order — the schema fingerprint's
    construction (GR #2048), over this layer's set."""
    import hashlib

    digest = hashlib.sha256()
    for statement in READ_STATEMENTS:
        digest.update(statement.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


_CREATE_TABLE = re.compile(r"^CREATE TABLE IF NOT EXISTS (\w+)")
_NOTIFY_TRIGGER = re.compile(
    r"^DROP TRIGGER IF EXISTS domainread_notify ON (\w+);")
_CREATE_VIEW = re.compile(r"^CREATE OR REPLACE VIEW (\w+)")
_MATVIEW = re.compile(
    r"CREATE MATERIALIZED VIEW IF NOT EXISTS (\w+)"
    r" AS SELECT \* FROM (\w+)")


def _probe(db, sql: str, params: tuple) -> bool:
    """One standing probe's answer, read in its own
    transaction: a catalog read, taking no lock on
    any domain relation. An unreadable probe answers
    that the object does not stand — a duplicate act,
    never a missed standing, the layer's fail-closed
    form."""
    try:
        row = db.execute(sql, params).fetchone()
        db.commit()
        return bool(row and row[0])
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
        return False


def _regclass_stands(db, name: str) -> bool:
    return _probe(db, "SELECT to_regclass(%s) IS NOT NULL",
                  (name,))


def _layer_census_stands(db) -> bool:
    """The read layer's object census, the agreement's
    second leg (GR #2210, in the schema record's
    form): every view the layer stands, the composed
    state view, every prepared panel, and the
    refresh's record table, each of its stated kind.
    The record alone is not the ground — a panel lost
    under an agreeing record (the gap GR #1891's
    deferred refresh waits on a re-application to
    recompose) must meet the diff, not the fast path.
    A catalog read, in its own transaction: it takes
    no lock on any relation the layer reads."""
    expected = {name: "v" for name, _ in _PANEL_VIEWS}
    expected["standing_state"] = "v"
    expected.update({name: "m" for name, _, _ in PANELS})
    expected["presentation_refreshes"] = "r"
    expected["presentation_privacy_marks"] = "r"
    expected["read_layer_standings"] = "r"
    found = dict(db.execute(
        "SELECT u.n, c.relkind"
        " FROM unnest(%s::text[]) AS u(n)"
        " LEFT JOIN pg_class c ON c.oid = to_regclass(u.n)",
        (list(expected),),
    ).fetchall())
    db.commit()
    return found == expected


def _view_columns(db, name: str) -> list:
    """A view's columns as the database carries them,
    in their standing order, each with its type as
    the database renders it — the prefix a
    CREATE OR REPLACE VIEW must preserve exactly:
    a replacement may append columns at the end, and
    may not rename, drop, reorder or retype one that
    stands."""
    return [
        tuple(row)
        for row in db.execute(
            "SELECT a.attname,"
            " format_type(a.atttypid, a.atttypmod)"
            " FROM pg_attribute a"
            " WHERE a.attrelid = %s::regclass"
            " AND a.attnum > 0 AND NOT a.attisdropped"
            " ORDER BY a.attnum",
            (name,),
        ).fetchall()
    ]


def _view_differs(db, name: str, statement: str,
                  token: str) -> tuple:
    """Whether the standing view's definition differs
    from this build's statement for it, and whether
    the difference is one a replacement cannot state
    — the pair the apply acts on. Both sides are
    deparsed by the database itself: the build's
    view is created under a probe name the apply
    alone uses, the two pg_get_viewdef readings are
    compared with the probe's name normalized out,
    and the probe is dropped in the same act. The
    comparison is exact — the deparser renders a
    definition one way — so an agreement is a proof
    the replacement would re-state the standing
    form, and the apply skips it and its exclusive
    lock with it. The probe takes share locks on the
    view's sources to stand at all, so it runs under
    a short lock bound: a probe that cannot stand
    answers that the view differs, and the
    replacement runs and waits in its own act — the
    fail-closed form again.

    The second answer reads the two column sets in
    the same act: where the standing columns do not
    stand as an exact prefix of the build's — a
    column renamed, dropped, reordered or retyped —
    CREATE OR REPLACE VIEW refuses the statement
    outright, and the apply's form is the drop and
    the recreate in the view's own act (GR #2258:
    the rename GR #2239 landed on the standing views
    met exactly this refusal in GR #2240's discharge,
    and the three views were dropped by hand; a
    hand act in a mechanical path is the defect, and
    renames are a standing evolution of the layer,
    not its last)."""
    probe = f"{name}__readprobe_{token}"
    try:
        db.execute("SET LOCAL lock_timeout = '2000ms'")
        if db.execute(
            "SELECT to_regclass(%s)", (name,)
        ).fetchone()[0] is None:
            db.rollback()
            return True, False
        db.execute(statement.replace(
            f"CREATE OR REPLACE VIEW {name}",
            f"CREATE OR REPLACE VIEW {probe}", 1))
        standing = db.execute(
            "SELECT pg_get_viewdef(%s::regclass)", (name,)
        ).fetchone()[0]
        probed = db.execute(
            "SELECT pg_get_viewdef(%s::regclass)", (probe,)
        ).fetchone()[0]
        standing_columns = _view_columns(db, name)
        probed_columns = _view_columns(db, probe)
        db.execute(f"DROP VIEW {probe}")
        db.commit()
        return (
            probed.replace(probe, name) != standing,
            probed_columns[: len(standing_columns)]
            != standing_columns,
        )
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
        return True, False


def apply_read_layer(db) -> dict:
    """Stand the read layer on a Postgres connection
    holding the domain schema — as a diff (GR #2210),
    in the acts' own form: the acts of
    :data:`READ_ACTS`, in order, each committed before
    the next begins (GR #1889), a failure rolling its
    own act back and leaving the acts before it
    standing. The apply opens by standing its own
    record's table and reading the record: where the
    record already names this build's fingerprint and
    the layer's object census stands whole beside it
    the apply stands down at once, having taken no lock
    on any relation the layer reads. Where it does
    not, each act is probed before it runs — a view
    whose deparsed definition already stands is not
    replaced, a view whose column set renames against
    the standing one is dropped and recreated in its
    act rather than refused (GR #2258), a notify
    trigger that stands is not re-stated, a prepared
    panel whose source view this apply did not
    replace is not rebuilt — so
    the exclusive locks an adoption takes are the
    changed objects' own, one act at a time, never
    the whole layer's at once (the form GR #2210
    cured: every view replaced and every panel
    rebuilt on every adoption, each replacement
    waiting behind whatever open transaction read
    the layer, until the deployment's bound killed
    the attempt). Where a wait still expires — a
    holder standing past the bound on one changed
    object — the refusal itself lands the holder's
    record in ``adoption_contentions`` and the
    failure raised names the holder in plain words
    (GR #2867). The statements stay idempotent
    re-statements, so a re-run completes the layer;
    the refresh record and the layer's standing
    record stand only with the completed standing,
    as they did. Returns the apply's own account:
    whether the record already stood (``standing``),
    and how many statements ran and how many the
    diff skipped. The connection is the caller's;
    this build stands no store of its own over it."""
    token = uuid.uuid4().hex[:8]
    executed = 0
    skipped = 0
    now_act = "standing the read layer's own record table"
    now_relation = "read_layer_standings"
    try:
        db.execute(_LOCK_WAIT_BOUND)
        db.commit()
        db.execute(_READ_LAYER_STANDINGS)
        db.commit()
        now_act = "reading the read layer's standing record"
        row = db.execute(
            "SELECT statements_hash, statements"
            " FROM read_layer_standings WHERE id = 1"
        ).fetchone()
        db.commit()
        if (
            row is not None
            and row[0] == read_layer_fingerprint()
            and row[1] == len(READ_STATEMENTS)
            and _layer_census_stands(db)
        ):
            return {
                "standing": True,
                "executed": 0,
                "skipped": len(READ_STATEMENTS),
            }
        replaced: set[str] = set()
        for act in READ_ACTS:
            joined = "\n".join(act)
            matview = _MATVIEW.search(joined)
            if matview is not None:
                name, source = matview.groups()
                if (
                    source not in replaced
                    and _regclass_stands(db, name)
                    and _regclass_stands(db, f"{name}_key")
                ):
                    skipped += len(act)
                    continue
                now_act = f"standing the prepared panel {name}"
                now_relation = name
                for statement in act:
                    db.execute(statement)
                db.commit()
                executed += len(act)
                continue
            act_skipped = 0
            for statement in act:
                view = _CREATE_VIEW.match(statement)
                if view is not None:
                    name = view.group(1)
                    differs, drop_first = _view_differs(
                        db, name, statement, token)
                    if not differs:
                        act_skipped += 1
                        continue
                    replaced.add(name)
                    now_act = f"replacing the view {name}"
                    now_relation = name
                    if drop_first:
                        # The rename leg (GR #2258): the
                        # statement's column set renames
                        # against the standing view's, a
                        # form CREATE OR REPLACE VIEW
                        # refuses — the view is dropped
                        # and recreated in this act
                        # instead. The cascade takes the
                        # view's dependents with it (its
                        # prepared panel, the composed
                        # state view and its panel); each
                        # stands later in the acts' order
                        # than the views it prepares, and
                        # the diff rebuilds each it finds
                        # absent or replaced, so the layer
                        # reads whole again at the apply's
                        # close, as the struck-view form
                        # already proved (GR #2210).
                        db.execute(
                            f"DROP VIEW IF EXISTS {name}"
                            " CASCADE")
                    db.execute(statement)
                    executed += 1
                    continue
                trigger = _NOTIFY_TRIGGER.match(statement)
                if trigger is not None:
                    now_act = ("restating the notify trigger"
                               f" on {trigger.group(1)}")
                    now_relation = trigger.group(1)
                    if _probe(
                        db,
                        "SELECT EXISTS (SELECT 1 FROM"
                        " pg_trigger WHERE tgname ="
                        " 'domainread_notify' AND tgrelid"
                        " = to_regclass(%s)"
                        " AND NOT tgisinternal)",
                        (trigger.group(1),),
                    ):
                        act_skipped += 1
                        continue
                    db.execute(statement)
                    executed += 1
                    continue
                table = _CREATE_TABLE.match(statement)
                if table is not None and _regclass_stands(
                    db, table.group(1)
                ):
                    act_skipped += 1
                    continue
                opening = next(
                    (line.strip() for line
                     in statement.splitlines()
                     if line.strip()), "")
                now_act = ("applying the read-layer"
                           f" statement opening: {opening}")
                now_relation = contention.statement_relation(
                    statement)
                db.execute(statement)
                executed += 1
            db.commit()
            skipped += act_skipped
        now_act = "writing the read layer's standing record"
        now_relation = "read_layer_standings"
        db.execute(
            "INSERT INTO presentation_refreshes (keys, form)"
            " VALUES (%s, 'build')",
            (["apply"],),
        )
        db.execute(
            _READ_LAYER_STANDING_WRITE,
            (read_layer_fingerprint(), len(READ_STATEMENTS)),
        )
        db.commit()
        return {
            "standing": False,
            "executed": executed,
            "skipped": skipped,
        }
    except Exception as exc:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the original failure is the record
        contention.refuse(
            db, exc, leg="read layer", act=now_act,
            relation=now_relation)
        raise
    finally:
        try:
            db.execute(_LOCK_WAIT_RESTORE)
            db.commit()
        except Exception:
            pass  # the caller's setting stands unrestored
            # only where the connection itself is gone;
            # the session that carries it is over either
            # way


#: The panels' dependency closure, read from the
#: database's own dependency graph (GR #2551): for
#: each prepared panel, the base tables its stored
#: query reaches, through every view between — the
#: walk the refresh scopes itself by. The graph is
#: the layer's own record of what each panel reads;
#: no hand-kept table list stands beside it to drift
#: as the views evolve (the form GR #2486 cured to).
_PANEL_CLOSURE = """
WITH RECURSIVE walk(panel, rel) AS (
    SELECT c.relname, c.oid
    FROM pg_class c
    WHERE c.relname = ANY(%s) AND c.relkind = 'm'
    UNION
    SELECT w.panel, d.refobjid
    FROM pg_depend d
    JOIN pg_rewrite r
      ON d.classid = 'pg_rewrite'::regclass
     AND d.objid = r.oid
    JOIN walk w ON r.ev_class = w.rel
    WHERE d.refobjid <> w.rel
)
SELECT w.panel, c.relname
FROM walk w
JOIN pg_class c ON c.oid = w.rel AND c.relkind = 'r'
"""


def _refresh_scope(db, keys: list) -> list:
    """The panels this cycle's keys reach, in the
    panels' standing order (GR #2551): a panel stands
    in the scope when a table its stored query reaches
    — read from the database's own dependency graph,
    above — is among the keys, and the composed state
    stands in it when any panel does, its composition
    reading the panels themselves. A panel that does
    not stand at the refresh's moment stands in every
    scope — the graph cannot speak for it, and the
    refresh's attempt is what draws the database's
    deferral (GR #1891). The whole set
    stands in the scope, exactly as the refresh ran
    before the scoping, when no keys are named, when
    a key names no notified table (the marks a stand
    lays down, or a name this layer does not know —
    the fail-closed form: an unread key recomposes
    whole rather than guess), or when the graph
    itself cannot be read. A key naming a notified
    table no panel reaches scopes to nothing: the
    prepared state cannot have moved through it, and
    the cycle stands as its record alone."""
    whole = [name for name, _, _ in PANELS]
    if not keys or any(key not in NOTIFIED_TABLES for key in keys):
        return whole
    try:
        rows = db.execute(_PANEL_CLOSURE, (whole,)).fetchall()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the whole set is the scope either way
        return whole
    keyset = set(keys)
    covered = {panel for panel, _ in rows}
    reached = {panel for panel, table in rows if table in keyset}
    # A panel the graph does not cover does not stand
    # at this moment — the re-application's gap a
    # cycle in flight meets (GR #1891): its inputs
    # cannot be read from a graph it is absent from,
    # so it stands in every scope, the refresh
    # attempts it, and the database's deferral keeps
    # the cycle's keys standing for the retry.
    reached |= {name for name in whole if name not in covered}
    if not reached:
        return []
    reached.add("presentation_state")
    return [name for name in whole if name in reached]


def refresh_presentation(db, keys=()) -> dict:
    """Refresh the prepared state, and record the
    refresh: the panels the cycle's keys reach (see
    :func:`_refresh_scope`), each recomputed by the
    database from its own definition — concurrently, so
    a draw never waits on the refresh — the panels
    first and the composed state last, then the
    refresh's record standing in
    ``presentation_refreshes`` with the keys that drove
    it. Returns the record as it stands, with the
    panels this cycle deferred named in its
    ``deferred`` — empty when the refresh completed
    whole.

    The connection must stand in autocommit: a
    concurrent refresh runs outside any transaction,
    as the mechanism requires. A view whose concurrent
    refresh the database refuses (its unique index
    disturbed) falls back to the plain form, and the
    record names the fallback — the prepared state
    still stands current, and the record says how it
    got there. A view that does not stand at this
    moment (undefined-table: the read layer's own
    re-application drops and recreates the panels it
    reshapes, and a cycle in flight across the drop
    meets the gap) defers instead of failing the
    cycle: the remaining panels refresh, the record's
    form names the deferral, and the caller's pending
    keys stand for the retry that recomposes the
    panel when it stands again (GR #1891 — the frozen
    census stood on a cycle this class ended)."""
    keys = sorted({str(key) for key in keys})
    form = "concurrent"
    deferred: list[str] = []
    scope = _refresh_scope(db, keys)
    for name, _, _ in PANELS:
        if name not in scope:
            continue
        try:
            db.execute(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {name}")
        except Exception as exc:
            state = getattr(exc, "sqlstate", None)
            if state == "42P01":
                deferred.append(name)
                continue
            if state != "55000":
                raise
            form = "plain"
            try:
                db.execute(f"REFRESH MATERIALIZED VIEW {name}")
            except Exception as exc2:
                if getattr(exc2, "sqlstate", None) != "42P01":
                    raise
                deferred.append(name)
    if deferred:
        form = "deferred"
    row = db.execute(
        "INSERT INTO presentation_refreshes (keys, form)"
        " VALUES (%s, %s)"
        " RETURNING generation, refreshed_at, keys, form",
        (keys, form),
    ).fetchone()
    return {
        "generation": row[0],
        "refreshed_at": row[1],
        "keys": list(row[2]),
        "form": row[3],
        "deferred": deferred,
    }


class PresentationRefresher:
    """The refresh's standing form in the serve's
    neighbourhood: a listener on the notification
    channel, waking on the writes' notices and
    refreshing the prepared state they name.

    The refresher owns its connection and stands it in
    autocommit — listening and concurrent refresh both
    live outside transactions. Notices accumulate as
    keys between cycles: a burst of writes under one
    wake is one refresh, its record naming every table
    the burst touched. The cycle is the caller's to
    drive (the serve's loop, a test, a command): poll
    for notices, then refresh what stands pending.

    The pending keys stand until a refresh completes
    whole (GR #1891): a cycle the database defers —
    a panel not standing at that moment — leaves its
    keys standing for the next cycle's retry, and a
    cycle that fails outright leaves them standing
    too, its error the caller's to survive. Nothing a
    failed or deferred cycle carried is cleared."""

    def __init__(self, db):
        db.autocommit = True
        self.db = db
        self._pending: set[str] = set()
        # The refresher's standing connection carries
        # its own name (GR #1692, domainconn's form):
        # it reaches the serve's loop as a read
        # connection, and the refresher's stand is
        # what renames it — its bound is its own,
        # not the reads'.
        from ..domainconn import name_connection

        name_connection(db, "serve-refresh")

    def listen(self) -> None:
        """Stand the listener on the channel."""
        self.db.execute(f"LISTEN {CHANNEL}")

    def mark(self, *keys: str) -> None:
        """Stand keys pending without a notice: a
        (re)stand of the ear (the serve's loop, on its
        first stand and every recovery) marks its
        stand, so the state recomposes whole — notices
        fired while no ear stood are lost by the
        channel's nature, and the stand's refresh is
        what closes that window. The refresh's record
        carries the mark among its keys, naming why it
        ran."""
        self._pending.update(str(key) for key in keys)

    def poll(self, timeout: float = 0.0) -> list[str]:
        """Collect the notices standing on the channel,
        waiting up to ``timeout`` seconds for the first:
        their keys join the pending set, and the keys
        this call gathered stand returned."""
        gathered = []
        for notice in self.db.notifies(timeout=timeout):
            gathered.append(notice.payload)
            self._pending.add(notice.payload)
        return gathered

    @property
    def pending(self) -> list[str]:
        """The keys standing unrefreshed."""
        return sorted(self._pending)

    def refresh_pending(self) -> dict | None:
        """Refresh the prepared state for the keys
        standing pending, if any stand: the refresh's
        record, or None when no notice has landed since
        the last refresh. The keys clear only when the
        refresh completes whole — a deferred cycle
        keeps them standing for the retry."""
        if not self._pending:
            return None
        record = refresh_presentation(self.db, self._pending)
        if not record["deferred"]:
            self._pending.clear()
        return record
