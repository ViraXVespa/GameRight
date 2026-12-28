from __future__ import annotations
import re


#: The apply's plan (GR #2210): every statement of
#: the schema's standing set, paired with the probe
#: that states whether its object already stands in
#: this build's form. The apply the adoption runs is
#: a diff, not a re-statement: a statement whose
#: object stands is skipped, and only a statement
#: carrying a real change asks for its relation's
#: exclusive lock. The form this replaces re-stated
#: all ninety-one statements on every adoption —
#: each ALTER, trigger pair, and view replacement
#: taking its exclusive lock whether or not anything
#: had changed — so one standing open transaction
#: anywhere in the set (a consumer whose cycle holds
#: its transaction across long work, the species
#: GR #2134's finding named on this deployment)
#: stalled the whole apply at that statement for the
#: holder's remaining life, and the deployment's
#: bound killed the attempt before the holder ended.
#:
#: The probes are catalog reads — they take no lock
#: on any domain relation, so the diff itself never
#: waits. A statement class with no probe stands
#: always-run, named per class below: the functions
#: (CREATE OR REPLACE FUNCTION takes no lock on any
#: table), and the constraint migrations in their
#: DO-block form, which already read the standing
#: definition and alter only where it lacks the new
#: form. The reading is the class's condition, not
#: its habit (GR #2048, the adoption lock train):
#: a block that discovers its standing by catching
#: the duplicate after the alter takes its table's
#: exclusive lock to learn what a catalog read
#: states for free, and behind standing readers
#: that grab starved the whole adoption — the
#: phase checks' block and the deferred references
#: stood in that form until this cure converted
#: them to the presence read (the constraint's
#: standing checked in pg_constraint before any
#: alter, each alter guarded by its own read). A
#: new constraint migration joins this class only
#: in the reading form. The claim view stands always-run beside
#: them: one view, its lock its own, its readers the
#: assigner's short draws — the probe that would
#: spare it (a deparsed-definition comparison) takes
#: share locks on the issue tables to run at all,
#: and the one lock it saves is not worth a second
#: waiting surface.
#:
#: A trigger statement is probed by the trigger's
#: existence: a standing trigger's definition lives
#: in its function, which the always-run function
#: statements re-state, so a trigger that stands
#: needs no re-statement of its own. A build that
#: changes a trigger's own clause (its timing, its
#: events, its WHEN) therefore carries the change as
#: a new migration — a drop of the old name beside
#: the new statement — never as an edit in place,
#: the schema's standing idiom for changes that land
#: on a database that already stands.


_CREATE_TABLE = re.compile(r"^CREATE TABLE IF NOT EXISTS (\w+)")
_ADD_COLUMN = re.compile(
    r"^ALTER TABLE (\w+) ADD COLUMN IF NOT EXISTS (\w+)")
_CREATE_INDEX = re.compile(
    r"^CREATE (?:UNIQUE )?INDEX IF NOT EXISTS (\w+)")
_TRIGGER_PAIR = re.compile(
    r"^DROP TRIGGER IF EXISTS (\w+) ON (\w+);")
_LONE_DROP = re.compile(r"^DROP TRIGGER IF EXISTS (\w+) ON (\w+)$")
_CREATE_TRIGGER = re.compile(r"^CREATE TRIGGER (\w+)")


def _regclass_probe(name: str) -> tuple[str, tuple]:
    return ("SELECT to_regclass(%s) IS NOT NULL", (name,))


def _column_probe(table: str, column: str) -> tuple[str, tuple]:
    return (
        "SELECT EXISTS (SELECT 1 FROM pg_attribute"
        " WHERE attrelid = to_regclass(%s)"
        " AND attname = %s AND NOT attisdropped)",
        (table, column),
    )


def _trigger_probe(name: str, table: str) -> tuple[str, tuple]:
    return (
        "SELECT EXISTS (SELECT 1 FROM pg_trigger"
        " WHERE tgname = %s"
        " AND tgrelid = to_regclass(%s)"
        " AND NOT tgisinternal)",
        (name, table),
    )


def _constraint_probe(name: str, table: str) -> tuple[str, tuple]:
    return (
        "SELECT EXISTS (SELECT 1 FROM pg_constraint"
        " WHERE conname = %s"
        " AND conrelid = to_regclass(%s))",
        (name, table),
    )


def build_plan(
    statements: tuple[str, ...],
    *,
    direction_relay_fk: str,
    worktree_job_fk: str,
) -> tuple[tuple[tuple[str, tuple] | None, tuple[str, ...]], ...]:
    """Pair the schema's statements with their
    standing probes, in the statements' standing
    order. A plan entry is (probe, statements): the
    probe None for an always-run entry, else a
    (sql, params) catalog read whose true answer —
    the object stands — skips the entry's statements
    whole. The lone drop-and-create trigger pair a
    migration carries as two statements (the
    observed-finish migration's form) plans as one
    entry, as the generated pairs already stand as
    one string."""
    plan: list[tuple[tuple[str, tuple] | None, tuple[str, ...]]] = []
    index = 0
    while index < len(statements):
        statement = statements[index]
        index += 1
        if statement is direction_relay_fk:
            plan.append((
                _constraint_probe(
                    "workers_direction_relay_fk", "workers"),
                (statement,),
            ))
            continue
        if statement is worktree_job_fk:
            plan.append((
                _constraint_probe(
                    "worktree_queue_job_fk", "worktree_queue"),
                (statement,),
            ))
            continue
        match = _CREATE_TABLE.match(statement)
        if match:
            plan.append((_regclass_probe(match.group(1)),
                         (statement,)))
            continue
        match = _ADD_COLUMN.match(statement)
        if match:
            plan.append((
                _column_probe(match.group(1), match.group(2)),
                (statement,),
            ))
            continue
        match = _CREATE_INDEX.match(statement)
        if match:
            plan.append((_regclass_probe(match.group(1)),
                         (statement,)))
            continue
        match = _TRIGGER_PAIR.match(statement)
        if match:
            plan.append((
                _trigger_probe(match.group(1), match.group(2)),
                (statement,),
            ))
            continue
        match = _LONE_DROP.match(statement)
        if match and index < len(statements):
            create = _CREATE_TRIGGER.match(statements[index])
            if create and create.group(1) == match.group(1):
                plan.append((
                    _trigger_probe(
                        match.group(1), match.group(2)),
                    (statement, statements[index]),
                ))
                index += 1
                continue
        plan.append((None, (statement,)))
    return tuple(plan)
