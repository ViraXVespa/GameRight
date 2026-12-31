from __future__ import annotations
import importlib
import pkgutil
from .conditions_declare import CORRECTED, FIRED, POSTURES


#: The conditions view's composition (GR #2207's
#: ledger, entry 10; built by GR #2356): discovery
#: at import. Every `conditions_sql_*` module in
#: this package declares its branches (its
#: module-level BRANCHES, each a conditions_declare
#: Branch: kind, SQL, posture, escalation lead-in);
#: the composition reads them in module name order,
#: declaration order within a module — the stated
#: order the view composes in — and joins their
#: arms under the one view. The hand-kept
#: composition line this replaces was the family's
#: rendezvous: every condition landing appended
#: its branch to the line (PR #2195's merge took
#: two landings' branches as a union on it). A
#: condition landing now declares its branch in
#: its own module — birthing the module if its
#: theme has none — and touches nothing here.
def _discover() -> tuple:
    package = importlib.import_module(__package__)
    found = []
    for info in pkgutil.iter_modules(package.__path__):
        if not info.name.startswith("conditions_sql_"):
            continue
        module = importlib.import_module(
            f".{info.name}", __package__)
        found.append((info.name, module.BRANCHES))
    branches = []
    for _name, declared in sorted(found):
        branches.extend(declared)
    return tuple(branches)


def _compose(branches: tuple) -> tuple:
    """The declarations, judged as they compose: a
    posture outside the vocabulary, a branch whose
    SQL does not picture its declared kind, or two
    branches of one kind disagreeing on posture or
    lead-in refuse the import loudly — a misdeclared
    branch fails at the composition, never silently
    in the view or the firing pass behind it."""
    by_kind = {}
    for branch in branches:
        if branch.posture not in POSTURES:
            raise ValueError(
                f"condition {branch.kind!r} declares the "
                f"unknown posture {branch.posture!r}")
        if f"'{branch.kind}'" not in branch.sql:
            raise ValueError(
                f"the branch declared for {branch.kind!r} "
                "does not picture that kind")
        prior = by_kind.setdefault(branch.kind, branch)
        if (prior.posture != branch.posture
                or prior.escalate_lead
                != branch.escalate_lead):
            raise ValueError(
                f"condition {branch.kind!r} is declared "
                "twice with different postures")
    return branches


#: Every declared branch, in the composition's
#: stated order.
CONDITION_BRANCHES = _compose(_discover())


#: The view itself: the branches picture their
#: six columns positionally, and the composition
#: names the columns once, here — so no branch's
#: place in the order carries the naming. (The
#: hand-kept form's first arm carried the aliases,
#: which made its order load-bearing past the
#: stated order; a discovery order that stood any
#: other arm first left the view's columns
#: unnamed, and the create refused.)
#:
#: The shared derivations stand hoisted at the
#: composition's head (GR #3004): the three
#: standing views the branches read between them
#: stand as materialized passes under their own
#: names — each CTE's body reads the standing
#: view, and every branch's reference binds the
#: pass — so the movements, the current set and
#: the observations each derive once per read of
#: the view, not once per branch that reads
#: them. The per-branch form re-derived all
#: three inside every arm of the Append, and the
#: repetition priced the view out of the read
#: standard (statement 72) though no single
#: branch stood over it.
_CONDITIONS_VIEW = (
    "CREATE OR REPLACE VIEW standing_conditions "
    "(condition, \"table\", row_id, key, ground, since)"
    " AS\n"
    "WITH standing_worker_movements AS MATERIALIZED "
    "(SELECT * FROM standing_worker_movements),\n"
    "standing_current_workers AS MATERIALIZED "
    "(SELECT * FROM standing_current_workers),\n"
    "standing_surface_observations AS MATERIALIZED "
    "(SELECT * FROM standing_surface_observations)\n"
    + "\nUNION ALL\n".join(
        branch.sql for branch in CONDITION_BRANCHES))


#: The kind sets the declarations compose (GR
#: #2207's ledger, entry 11): the reconciler's
#: firing set is the fired kinds, its escalation
#: set the fired kinds carrying a lead-in — both
#: read from the declarations at load, never
#: restated. The corrected kinds stand named for
#: the record: the postures the pass's own
#: corrections answer, stated on the same
#: declarations.
_FIRED_KINDS = tuple(dict.fromkeys(
    branch.kind for branch in CONDITION_BRANCHES
    if branch.posture == FIRED))

_CORRECTED_KINDS = tuple(dict.fromkeys(
    branch.kind for branch in CONDITION_BRANCHES
    if branch.posture == CORRECTED))

_ESCALATING_LEADS = {
    branch.kind: branch.escalate_lead
    for branch in CONDITION_BRANCHES
    if branch.escalate_lead is not None}
