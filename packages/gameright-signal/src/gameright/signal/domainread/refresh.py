from __future__ import annotations
import re
import uuid
from ..domainschema import contention
from .notify import CHANNEL, NOTIFIED_TABLES
from .panels import READ_ACTS, READ_STATEMENTS, _PANEL_VIEWS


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
    form): every view the layer stands and the marks
    derivation's table, each of its stated kind. (The
    composed state view, the prepared panels and the
    refresh's record table stood in this census until
    Step 6e (GR #2993) retired them; the panels are
    their views now, counted among the views.)
    The record alone is not the ground — a view lost
    under an agreeing record must meet the diff, not
    the fast path.
    A catalog read, in its own transaction: it takes
    no lock on any relation the layer reads."""
    expected = {name: "v" for name, _ in _PANEL_VIEWS}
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
    trigger that stands is not re-stated — so
    the exclusive locks an adoption takes are the
    changed objects' own, one act at a time, never
    the whole layer's at once (the form GR #2210
    cured: every view replaced on every adoption,
    each replacement
    waiting behind whatever open transaction read
    the layer, until the deployment's bound killed
    the attempt). Where a wait still expires — a
    holder standing past the bound on one changed
    object — the refusal itself lands the holder's
    record in ``adoption_contentions`` and the
    failure raised names the holder in plain words
    (GR #2867). The statements stay idempotent
    re-statements, so a re-run completes the layer;
    the layer's standing record stands only with
    the completed standing, as it did. Returns the
    apply's own account:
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
                now_act = f"standing the panel {name}"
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
                        # view's dependents with it; each
                        # stands later in the acts' order
                        # than the views it reads, and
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
