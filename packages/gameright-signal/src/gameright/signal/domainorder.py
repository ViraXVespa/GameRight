"""The house order on the domain layer (GR #1558,
under GR #1935): a standing constraint on seating,
authored once on the board and read by the machinery
that seats.

The design of record is GR #1187's design record
(on its face, 2026-12-23), §5. Its settled ground,
re-stated here as this module's charter:

- **The order is a board-authored record** — an open
  issue carrying the label ``house-order``, authored
  once on the board like a grouping, and derived
  one-way into this layer exactly as the issues and
  their labels are derived. No second authoring home
  stands: the board is the one source of truth, and
  this module authors nothing.
- **Its terms ride the record in the board's own
  field vocabulary** — labels on the order issue,
  read off its derived label rows:
  ``pool:<label>`` names the pool, one label per
  term — a grouping stands in the pool when its
  umbrella or any of its members carries a named
  label; ``scope:<desk>`` narrows the order's scope
  to the named desks (none standing: the order
  scopes the house); ``except:<token>`` names an
  exception — a desk of that name the order does not
  bind, or work carrying that label, which seats
  despite the order; ``lift:<label>`` states the
  order's board condition — the order reads lifted
  when no open issue carries the named label. The
  order's own closing is the other lift, the
  Author's word entered as a record, in the same
  form. Its mechanics stand as a ``Mechanics:``
  field line in its body (``finish-current``, the
  specimen's own, or ``immediate``): the layer seats
  only at finishes and holds no recall act, so both
  mechanics bind new seatings the same way here —
  the field stands on the record as its term, and
  the read surface states it.
- **An order with no pool term binds nothing.** Its
  pool stands unnamed on its face, so it constrains
  no seating; the read surface shows the empty pool
  standing, which is the record's own incompleteness
  stated as data, not a silent halt on all seating.
- **The consumer's read.** The refill consumer reads
  the standing order that scopes the freed seat's
  desk at draw time (:func:`standing_order`), and
  judges the draw's pick against it
  (:func:`excluded_by`): a seating the order
  excludes stands unfilled with the order as its
  named leg, in the outcome form the consumer
  already speaks. The order is a judgment among the
  consumer's own — beside readiness and the reserve
  — not a draw behaviour and not a second seating
  path: the draw and S1's shadow computation stand
  untouched by it, and the grading reads the shadow's
  pick against the outcome's own words, which name
  the order.
- **Nonconformance is a derivation, not a
  receipt.** A Job standing open, opened inside a
  standing order's window, naming work outside its
  pool stands as a standing condition in the read
  layer's ``standing_conditions`` (GR #1822's form)
  — noticed by reading, never by a human looking.
  The window of a standing order is its standing
  span: from the moment its record landed in this
  layer to the read.

The connection is the caller's, on the flagship's
terms.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

#: The label an issue carries to stand as a house
#: order: triage's naming on the board, derived with
#: its labels like every board term in this layer.
ORDER_LABEL = "house-order"

#: The order's term labels, in the board's colon
#: vocabulary: the prefix names the term, the rest
#: of the label is the term's value.
POOL_PREFIX = "pool:"
SCOPE_PREFIX = "scope:"
EXCEPT_PREFIX = "except:"
LIFT_PREFIX = "lift:"

#: The mechanics the record names: the order binds
#: new seatings while standing work finishes (the
#: specimen's own mechanic, and the form that stands
#: where the field names nothing the record knows),
#: or immediate — which this layer honours the same
#: way, holding no act that recalls a standing seat.
MECHANICS_FINISH_CURRENT = "finish-current"
MECHANICS_IMMEDIATE = "immediate"
MECHANICS_WORDS = (MECHANICS_FINISH_CURRENT, MECHANICS_IMMEDIATE)
DEFAULT_MECHANICS = MECHANICS_FINISH_CURRENT

_MECHANICS_LINE = re.compile(
    r"(?m)^Mechanics:[ \t]*([A-Za-z0-9-]+)")


@dataclass(frozen=True)
class Order:
    """One standing house order, as the board record
    states it and this layer derives it: the issue
    that carries it, the pool it constrains seating
    to (board labels), the desks it scopes (empty:
    the house), its named exceptions, the board
    labels whose emptying lifts it, and its
    mechanics in the record's own word."""

    issue_id: int
    issue_number: int
    repository_id: int
    pool: tuple
    scope: tuple
    exceptions: tuple
    lift_labels: tuple
    mechanics: str


def mechanics_of(body: str) -> str:
    """The mechanics the record's field line names,
    in the record's own word; the standing default
    where the line names nothing the record knows."""
    match = _MECHANICS_LINE.search(body or "")
    if match and match.group(1) in MECHANICS_WORDS:
        return match.group(1)
    return DEFAULT_MECHANICS


def _terms(labels) -> tuple[tuple, tuple, tuple, tuple]:
    pool, scope, exceptions, lift = [], [], [], []
    for label in labels:
        if label.startswith(POOL_PREFIX):
            pool.append(label[len(POOL_PREFIX):])
        elif label.startswith(SCOPE_PREFIX):
            scope.append(label[len(SCOPE_PREFIX):])
        elif label.startswith(EXCEPT_PREFIX):
            exceptions.append(label[len(EXCEPT_PREFIX):])
        elif label.startswith(LIFT_PREFIX):
            lift.append(label[len(LIFT_PREFIX):])
    return tuple(pool), tuple(scope), tuple(exceptions), tuple(lift)


def _lifted(db, lift_labels) -> bool:
    """The order's stated board condition, read
    resolved: a named label whose open population
    stands empty lifts the order that names it."""
    for label in lift_labels:
        row = db.execute(
            "SELECT 1 FROM issues i"
            " JOIN issue_labels l ON l.issue_id = i.id"
            " WHERE i.state = 'open' AND l.label = %s"
            " LIMIT 1",
            (label,),
        ).fetchone()
        if row is None:
            return True
    return False


def standing_order(db, desk: str) -> Order | None:
    """The standing order that scopes one desk, read
    without taking: the first order in the record's
    order — an open issue carrying the order label —
    whose pool stands named, whose scope names the
    desk or the house, which does not except the
    desk, and which stands unlifted. None where no
    order scopes the desk. The read takes nothing and
    locks nothing; the board remains the one source
    of truth, and this read derives from it at the
    draw's moment."""
    candidates = db.execute(
        "SELECT o.id, o.number, o.repository_id, o.body"
        " FROM issues o"
        " WHERE o.state = 'open'"
        "   AND EXISTS ("
        "       SELECT 1 FROM issue_labels l"
        "       WHERE l.issue_id = o.id AND l.label = %s)"
        " ORDER BY o.id",
        (ORDER_LABEL,),
    ).fetchall()
    for issue_id, number, repository_id, body in candidates:
        labels = [row[0] for row in db.execute(
            "SELECT label FROM issue_labels"
            " WHERE issue_id = %s ORDER BY label",
            (issue_id,)).fetchall()]
        pool, scope, exceptions, lift = _terms(labels)
        if not pool:
            continue
        if scope and desk not in scope:
            continue
        if desk in exceptions:
            continue
        if _lifted(db, lift):
            continue
        return Order(
            issue_id=int(issue_id), issue_number=int(number),
            repository_id=int(repository_id), pool=pool,
            scope=scope, exceptions=exceptions,
            lift_labels=lift, mechanics=mechanics_of(body))
    return None


def excluded_by(db, order: Order, grouping) -> str | None:
    """The draw's pick judged against the order: the
    exclusion's account in plain words where the
    order excludes the grouping, or None where the
    seating stands under the order — the grouping
    excepted (its umbrella or a member carrying an
    exception's label), or in the pool (its umbrella
    or a member carrying a pool label). The grouping
    seats whole or not at all, so its standing under
    the order is judged on the umbrella and its
    members together."""
    ids = [grouping.umbrella_id]
    ids += [m.issue_id for m in grouping.members]
    labels = {row[0] for row in db.execute(
        "SELECT DISTINCT label FROM issue_labels"
        " WHERE issue_id = ANY(%s)",
        (ids,)).fetchall()}
    excepted = [token for token in order.exceptions if token in labels]
    if excepted:
        return None
    if any(term in labels for term in order.pool):
        return None
    return (
        "the grouping carries none of the order's pool "
        f"labels ({', '.join(order.pool)}) on its umbrella "
        "or its members, and no exception names it")
