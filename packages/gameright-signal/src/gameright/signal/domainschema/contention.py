from __future__ import annotations

"""The adoption contention record (GR #2867, shape
(c)): when an apply — the schema's or the read
layer's — dies on its lock bound, the refusal itself
lands the record of what it waited on.

The form this cures: an adoption failing at its lock
bound named nothing. The driver's words ("canceling
statement due to lock timeout") carried no holder,
``log_lock_waits`` stood off on the server, and the
desk's hand-read of ``pg_stat_activity`` was the only
route to the name — twice in one night (GR #2865's
unnameable holder; GR #2867's two specimens, a
consumer's pass-long transaction holding the adoption
past its bound while the deployment's cycles retried
against it). A server setting is not the record's
form: the repo cannot carry it to another
deployment's server, and it writes to a log no layer
reads. The apply reads the lock state directly
instead, in the refusal's own act.

The record: one row in ``adoption_contentions`` per
refusal — the moment, the apply's leg, the act it was
performing, and the standing holder the act waited
on: its application name, its backend pid, its
session state, its transaction's age, and the
statement it stands on. The holder is read after the
refused act's rollback, from ``pg_locks`` joined to
``pg_stat_activity``: the sessions holding granted
locks on the relation the act names (a changed
view's share holders above all), or the advisory
lock's holder where the act was the schema apply's
own lock. The longest-standing transaction among
them is the holder the bound expired against. The
table is stood by the write itself (``CREATE TABLE
IF NOT EXISTS``, the read layer's standings' own
form), so the record stands even where the schema
apply is the leg that died — no migration carries
it, and it stands in no schema inventory. The row
commits in the refusal's own transaction, after the
rollback, on the apply's own connection; where the
connection itself is gone the record cannot stand,
and the original failure is the record, exactly as
the applies' rollback discipline already states.

The failure the apply raises is
:class:`AdoptionContention`: its words name the
holder and the act in plain language, so the
deployment updater's cycle log and a hand run alike
carry the name in the act, and the next cycle's
retry meets a record, not a mystery.
"""
import re


#: The record's table, stood by the write itself:
#: one row per refusal, in the refusal's own
#: transaction. No history twin stands for it — the
#: row is the refusal's account, written once and
#: never restated.
_CONTENTIONS_TABLE = """CREATE TABLE IF NOT EXISTS adoption_contentions (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    refused_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    leg TEXT NOT NULL,
    act TEXT NOT NULL,
    holder_application TEXT,
    holder_pid INTEGER,
    holder_state TEXT,
    holder_xact_age INTERVAL,
    holder_statement TEXT
)"""


#: The holder of a granted lock on one relation: the
#: longest-standing open transaction among the
#: sessions (other than the apply's own) holding a
#: granted lock on it — a changed view's share
#: holders, in the specimens that priced this build.
_RELATION_HOLDER = """
SELECT a.application_name, l.pid, a.state,
       clock_timestamp() - a.xact_start AS xact_age,
       a.query
FROM pg_locks l
JOIN pg_stat_activity a ON a.pid = l.pid
WHERE l.relation = %s::regclass
  AND l.granted
  AND l.pid <> pg_backend_pid()
  AND a.xact_start IS NOT NULL
ORDER BY a.xact_start
LIMIT 1
"""


#: The holder of the schema apply's advisory lock:
#: the lock stands in pg_locks under the key's own
#: coordinates (classid 0, objid the key's hashtext,
#: read on the server's own form).
_ADVISORY_HOLDER = """
SELECT a.application_name, l.pid, a.state,
       clock_timestamp() - a.xact_start AS xact_age,
       a.query
FROM pg_locks l
JOIN pg_stat_activity a ON a.pid = l.pid
WHERE l.locktype = 'advisory'
  AND l.granted
  AND l.pid <> pg_backend_pid()
  AND l.classid = 0
  AND l.objid = hashtext(%s)::oid
ORDER BY a.xact_start NULLS LAST
LIMIT 1
"""


#: The relation a statement names, for the applies'
#: act tracking: the object the statement's lock wait
#: stands on, read from the statement's own opening.
#: A statement naming no relation the record can key
#: on (a function, a comment, a seed over an unnamed
#: form) answers None, and the record falls back to
#: the leg's own lock or to the holderless form.
_RELATION_PATTERNS = (
    re.compile(
        r"^\s*CREATE\s+(?:UNIQUE\s+)?INDEX\s+"
        r"(?:IF\s+NOT\s+EXISTS\s+)?\S+\s+ON\s+(\w+)",
        re.IGNORECASE),
    re.compile(
        r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?TRIGGER\s+"
        r"\S+.*?\bON\s+(\w+)",
        re.IGNORECASE | re.DOTALL),
    re.compile(
        r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?"
        r"(?:TABLE|VIEW|MATERIALIZED\s+VIEW)\s+"
        r"(?:IF\s+NOT\s+EXISTS\s+)?(\w+)",
        re.IGNORECASE),
    re.compile(
        r"^\s*ALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(\w+)",
        re.IGNORECASE),
    re.compile(
        r"^\s*DROP\s+TRIGGER\s+(?:IF\s+EXISTS\s+)?"
        r"\S+\s+ON\s+(\w+)", re.IGNORECASE),
    re.compile(
        r"^\s*DROP\s+(?:TABLE|VIEW|INDEX)\s+"
        r"(?:IF\s+EXISTS\s+)?(\w+)", re.IGNORECASE),
    re.compile(r"^\s*INSERT\s+INTO\s+(\w+)",
               re.IGNORECASE),
    re.compile(r"^\s*UPDATE\s+(\w+)", re.IGNORECASE),
)


def statement_relation(statement):
    """The relation one statement names, or None
    where its form names none the record can key
    on."""
    for pattern in _RELATION_PATTERNS:
        match = pattern.match(statement)
        if match is not None:
            return match.group(1)
    return None


class AdoptionContention(Exception):
    """An apply refused on its lock bound, naming the
    standing holder in plain words: the leg, the act
    it was performing, and the session it waited on.
    The refusal's row stands in
    ``adoption_contentions``; this failure is its
    spoken form, for the cycle log and the hand run
    alike."""


def is_lock_timeout(exc) -> bool:
    """Whether a failure is the driver's lock-timeout
    refusal: the lock manager's own refusal, state
    55P03, named in its own words ("canceling
    statement due to lock timeout"). Read by state
    and message together — a lock refused on another
    ground (a NOWAIT refusal shares the state and
    names itself otherwise), and a statement
    cancelled for another ground entirely (a user's
    interrupt, a statement timeout), is not a
    contention and lands no row."""
    if getattr(exc, "sqlstate", None) != "55P03":
        return False
    return "lock timeout" in str(exc)


def _holder(db, relation, advisory):
    """The standing holder the refused act waited on,
    or None where none stands to be read — the holder
    may have closed between the refusal and this read,
    and the record states that as it stands."""
    if relation is not None:
        row = db.execute(_RELATION_HOLDER, (relation,)).fetchone()
        if row is not None:
            return row
    if advisory is not None:
        row = db.execute(_ADVISORY_HOLDER, (advisory,)).fetchone()
        if row is not None:
            return row
    return None


def record_contention(db, *, leg, act, relation=None,
                      advisory=None):
    """Land the refusal's row and return the holder it
    names (a dict, or None where no holder stands to
    be read). The caller has rolled the refused act
    back; this write is the refusal's own transaction,
    committed here. A failure of the record itself
    never masks the refusal: it answers None and the
    caller raises the contention in its holderless
    form, the original failure chained."""
    try:
        db.execute(_CONTENTIONS_TABLE)
        holder = _holder(db, relation, advisory)
        if holder is None:
            db.execute(
                "INSERT INTO adoption_contentions"
                " (leg, act) VALUES (%s, %s)",
                (leg, act))
            db.commit()
            return None
        db.execute(
            "INSERT INTO adoption_contentions"
            " (leg, act, holder_application, holder_pid,"
            " holder_state, holder_xact_age, holder_statement)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (leg, act, holder[0], holder[1], holder[2],
             holder[3], holder[4]))
        db.commit()
        return {
            "application": holder[0],
            "pid": holder[1],
            "state": holder[2],
            "xact_age": holder[3],
            "statement": holder[4],
        }
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # the connection is gone; the original
            # failure is the record
        return None


def refuse(db, exc, *, leg, act, relation=None,
           advisory=None) -> None:
    """The applies' refusal act, shared: where the
    failure is the lock bound's, land the contention
    record and raise :class:`AdoptionContention`
    naming the holder in plain words; any other
    failure returns untouched, and the caller's own
    raise stands. The caller calls this after its
    rollback, inside its except, before its raise."""
    if not is_lock_timeout(exc):
        return
    holder = record_contention(
        db, leg=leg, act=act, relation=relation,
        advisory=advisory)
    if holder is not None:
        raise AdoptionContention(
            f"the {leg} adoption was refused at its lock "
            f"bound while {act}: the standing holder is "
            f"{holder['application'] or 'an unnamed session'} "
            f"(pid {holder['pid']}, {holder['state']}, its "
            f"transaction standing {holder['xact_age']} old, "
            f"on the statement: {holder['statement']}) — the "
            f"refusal stands recorded in adoption_contentions"
        ) from exc
    raise AdoptionContention(
        f"the {leg} adoption was refused at its lock bound "
        f"while {act}: no holder stands to be read — it "
        f"closed between the refusal and the record — and "
        f"the refusal stands recorded in "
        f"adoption_contentions"
    ) from exc
