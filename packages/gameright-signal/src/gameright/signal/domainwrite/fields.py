from __future__ import annotations

"""The issue fields' write side (GR #3187): a field
delivery's carrying, read and recorded on the
issue's own record.

The platform's issue fields — Priority and Severity
the standing pair — carry their standings in the
field's own vocabulary, and the layer's record of a
standing is this table's row: one row per (issue,
field) for a field standing set, no row for a field
standing unset (the SQL Design desk's form (a) on
GR #3186: the standing value is recorded on the
issue's record and judged at the write; absence is
the unset standing — no null, no sentinel). A live
API read inside the write stands refused in that
verdict: the API faces are the verification route,
never the write path.

A field change arrives as an ``issues`` delivery —
``field_added`` when a value is set or changed,
``field_removed`` when one is cleared; the action
word does not distinguish a first set from a value
change, so no judgment reads it for more than the
delivery's class. The delivery carries the field,
its new value, and — on a change — the previous
value, under ``issue_field``, ``issue_field_value``
and ``changes.issue_field_value.from`` (GitHub's
documented carrying, verified against a live
delivery in this build's specimens before any
judgment relied on it — GR #3186's first
precision). The parse below reads exactly that
carrying, tolerantly in the value's own shape (the
single-select value rides under the value node's
``option`` — its name the standing — with ``value``
null beside it, the form the platform's own schema
documents and GR #3187's live specimen read back;
a plainer node carrying the value under
``name``/``value``/``text`` reads the same):

- a field delivery whose carrying does not resolve
  — no field named, or a set carrying no value —
  records nothing and is NAMED in the act's result
  (``issue.field_unrecorded``), never silently
  skipped: the dead-letter discipline, the one
  refused outcome being a field change the layer
  dropped without a word.
- where the carrying states a previous value, the
  judgment reads it against the recorded prior
  before judging: a disagreement names a hole in
  the record in the act's result
  (``issue.field_prior_disagreement``) and no
  crossing is judged on a false prior (GR #3186's
  second precision). The new standing still
  records — the delivery states it, and the record
  heals forward from the platform's own word; what
  does not happen is a judgment built on the prior
  the disagreement just falsified.

The population's synthesized deliveries carry no
field carrying — the corpus record the population
reconciles from is the platform's issue object,
which carries labels and no field values — and
their action word is the reconciliation's own,
excluded from the field judgment by name in the
caller (GR #3121's population discipline, carried
over): the population neither writes nor clears a
field standing, and lands no field entry.
"""

#: The delivery actions that carry a field change.
FIELD_ACTIONS = ("field_added", "field_removed")


def _value_of(node) -> str | None:
    """One carried value, in the value's own shape:
    the option's name stated plainly, an object
    carrying it under ``name``/``value``/``text``, a
    numeric value stated as its word, or — the
    single-select form the platform's own schema
    documents, read at GR #3187's live specimen —
    a node whose chosen option rides under
    ``option`` (its name the value), ``value``
    standing null beside it. Anything else
    resolves to no value."""
    if node is None:
        return None
    if isinstance(node, str):
        return node or None
    if isinstance(node, (int, float)):
        return str(node)
    if isinstance(node, dict):
        for key in ("name", "value", "text"):
            value = node.get(key)
            if isinstance(value, str) and value:
                return value
            if isinstance(value, (int, float)):
                return str(value)
        option = node.get("option")
        if option is not None:
            resolved = _value_of(option)
            if resolved:
                return resolved
        options = node.get("options")
        if isinstance(options, list) and options:
            return _value_of(options[0])
    return None


def field_carrying(payload: dict):
    """A field delivery's carrying, resolved:
    ``(field, value, previous)`` — the field's name
    as the platform states it, the new standing
    (``None`` on a clear), and the previous standing
    the carrying states (``None`` where it states
    none). A carrying that does not resolve returns
    ``(None, None, None)`` and the caller names it
    in the act's result."""
    field_node = payload.get("issue_field") or {}
    field = field_node.get("name") if isinstance(
        field_node, dict) else None
    if not isinstance(field, str) or not field:
        return None, None, None
    action = str(payload.get("action", ""))
    changes = payload.get("changes") or {}
    previous = _value_of(
        (changes.get("issue_field_value") or {}).get("from")
        if isinstance(changes, dict) else None)
    if action == "field_removed":
        return field, None, previous
    value = _value_of(payload.get("issue_field_value"))
    if value is None:
        return None, None, None
    return field, value, previous


def field_standings(db, issue_id: int) -> dict[str, str]:
    """The issue's recorded field standings, by field
    name: the write's prior, read in the write's own
    transaction before the delivery's recording."""
    return {
        str(row[0]): str(row[1]) for row in db.execute(
            "SELECT field, value FROM issue_field_values"
            " WHERE issue_id = %s", (issue_id,),
        ).fetchall()
    }


def record_field_standing(db, issue_id: int,
                          field: str, value: str | None) -> None:
    """The standing's recording: a set lands (or
    re-states) the field's one row; a clear retires
    it — absence is the unset standing."""
    if value is None:
        db.execute(
            "DELETE FROM issue_field_values"
            " WHERE issue_id = %s AND field = %s",
            (issue_id, field))
    else:
        db.execute(
            "INSERT INTO issue_field_values"
            " (issue_id, field, value) VALUES (%s, %s, %s)"
            " ON CONFLICT (issue_id, field)"
            " DO UPDATE SET value = EXCLUDED.value",
            (issue_id, field, value))
