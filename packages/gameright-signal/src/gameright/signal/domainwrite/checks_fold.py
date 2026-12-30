from __future__ import annotations

"""The pull request row's ``checks`` record, and the
fold that lands runs on it (GR #2593).

The record's shape: check name -> check suite ->
fact, one standing run per (name, suite) — the
suite's newest. A fact carries the run's own fields
as the write side lands them: ``state``,
``conclusion``, ``updated_at`` (the run's completion
where it stands, else its start), ``head_sha``,
``started_at``, ``suite`` (the check suite's id, or
None where the run carries none — its key in the
record is then the empty string), and ``run_id``.
Derived entries (the staleness cure's re-reads,
GR #2446) carry ``derived`` with their ground
beside the same fields. A settled failing fact may
also carry ``reason`` — the fail reason the serve's
cure derived from the run's own annotations and
landed on the standing fact (GR #2864): the one
member the webhook carriage never lands, stated by
the run itself, read by the verdict composition.

The shape this replaces keyed the record by name
alone, one fact per name: a newer run of the same
name from a second suite overwrote a settled run's
record by name, and every derivation downstream
judged a record the overwritten run was absent
from (probe P5b, GR #2584 — the divergence this
module's course cures). The board's own record
keys a run by its suite; the layer's record now
carries the same dimension, and the read layer
judges the standing runs by the cluster rule the
file form states (the core judge's, issue #865):
newest cluster per name per suite, a settled
failure dominating a disagreeing suite-mate.

The fold's replacement rule, per (name, suite)
slot: an incoming run takes the slot where its
stamps are at least the standing run's — ordered
by ``started_at``, then ``updated_at``, a missing
stamp sorting as no stamp. The same run's lifecycle
(one start, a growing completion) replaces in
place; a re-run (a later start) replaces; a run
from the same suite with an older start never
overwrites a newer standing run, so out-of-order
and retried deliveries cannot move the record
backwards. A derived entry is the board's current
word for the very run standing in its slot — the
re-read restates that run — so it takes the slot
where its own stamp is at least the standing
run's ``updated_at``, and keeps the standing
run's ``started_at`` and ``run_id`` where the
re-read carries none. Where the name's one
standing slot carries no suite, the entry is
that slot's run restated and the slot takes the
re-read's suite as its key, the suite now known;
where the slot's suite is known and the re-read
names another, the entry lands in its own slot
— an entry never adopts a slot whose run it is
not.

The transitional form: a name whose standing value
is a bare fact (the pre-cure shape, one record per
name) is that name's suite-less standing — it wraps
under the empty suite key at the first landing for
the name, and reads flatten it as one run with no
suite and no start. No backfill stands: the
standing population's overwritten twins do not
come back, and the cure governs records landed
after it.
"""
import copy

from ..githubadapter import parse_ts


def _stamp(value) -> float:
    """One carried stamp as an epoch, or 0.0 where
    the stamp cannot be read: a stamp the record
    cannot read sorts as no stamp (the read layer's
    discipline, carried whole)."""
    if value is None or value == "":
        return 0.0
    try:
        return parse_ts(str(value))
    except ValueError:
        return 0.0


def _is_fact(value) -> bool:
    """Whether a name's standing value is a bare
    fact (the pre-cure shape) rather than a suite
    map: a fact states its run's state; a suite map
    states nothing but its suites' facts."""
    return isinstance(value, dict) and "state" in value


def suite_key(fact: dict) -> str:
    """A fact's key in its name's suite map: the
    check suite's id as text, or the empty string
    where the run carries no suite."""
    suite = fact.get("suite")
    return "" if suite is None else str(suite)


def wrap_checks(checks) -> dict:
    """The standing record in the cured shape: each
    name maps to its suite map, a bare fact wrapping
    under the empty suite key. The input is not
    mutated."""
    wrapped: dict = {}
    for name, value in (checks or {}).items():
        if _is_fact(value):
            wrapped[name] = {suite_key(value): value}
        elif isinstance(value, dict):
            wrapped[name] = value
        else:
            wrapped[name] = {}
    return wrapped


def fold_run(checks, name: str, fact: dict) -> dict:
    """The record with one run folded into its
    (name, suite) slot under the replacement rule.
    Returns the new record; the input is not
    mutated."""
    record = copy.deepcopy(wrap_checks(checks))
    suites = record.setdefault(name, {})
    key = suite_key(fact)
    standing = suites.get(key)
    if standing is not None:
        incoming = (_stamp(fact.get("started_at")),
                    _stamp(fact.get("updated_at")))
        current = (_stamp(standing.get("started_at")),
                   _stamp(standing.get("updated_at")))
        if incoming < current:
            return record
    suites[key] = fact
    return record


def fold_derived(checks, name: str, fact: dict) -> dict:
    """The record with one derived entry folded in:
    the re-read's word for the run standing in its
    slot. The entry takes the slot where its stamp
    is at least the standing run's ``updated_at``,
    and keeps the standing run's ``started_at``
    and ``run_id`` where the re-read carries none
    — the run's start and its identity do not move
    when its settlement is restated. Where the
    name's one standing slot carries no suite —
    a pre-cure fact, or a delivery that named
    none — the entry is that slot's run restated:
    its suite was never the record's to know, so
    the slot takes the re-read's suite as its
    key, the suite now known. Where the standing
    slot's suite is known and the re-read names
    another, the entry is a different run: it
    lands in its own slot, and the standing slot
    stands for its own settlement — an entry
    never adopts a slot whose run it is not
    (the P5b re-run's first read, GR #2593: a
    re-read entry for one suite's settled run,
    folded into the lone standing slot of a
    second suite whose run stood queued, kept
    that run's id and start under the first
    suite's key — a record naming a run that
    never stood in that suite)."""
    record = copy.deepcopy(wrap_checks(checks))
    suites = record.setdefault(name, {})
    key = suite_key(fact)
    target = key
    if key not in suites and len(suites) == 1:
        only = next(iter(suites))
        if only == "":
            target = only
    standing = suites.get(target)
    if standing is not None:
        if _stamp(fact.get("updated_at")) < _stamp(
                standing.get("updated_at")):
            return record
        keep = {}
        if not fact.get("started_at") and standing.get(
                "started_at"):
            keep["started_at"] = standing["started_at"]
        if fact.get("run_id") is None and standing.get(
                "run_id") is not None:
            keep["run_id"] = standing["run_id"]
        if keep:
            fact = {**fact, **keep}
    if target != key:
        del suites[target]
    suites[key] = fact
    return record


def flatten_checks(checks) -> list[dict]:
    """The record's standing runs as one flat list,
    each fact carrying its ``name`` beside its own
    fields — the shape derivations judge. A bare
    fact (the pre-cure shape) flattens as one run
    with no suite."""
    runs: list[dict] = []
    for name, value in (checks or {}).items():
        if _is_fact(value):
            runs.append({**value, "name": name})
        elif isinstance(value, dict):
            for fact in value.values():
                if isinstance(fact, dict):
                    runs.append({**fact, "name": name})
    return runs


def turn_over(checks, head: str) -> dict:
    """The record turned over to a new head
    (GR #1899): per name, the suite slots whose
    fact names the new head survive; a name left
    with no slot drops. The pre-cure shape turns
    over by the same rule, its bare fact judged as
    one slot."""
    record: dict = {}
    for name, suites in wrap_checks(checks).items():
        kept = {
            key: fact
            for key, fact in suites.items()
            if str(fact.get("head_sha") or "") == head
        }
        if kept:
            record[name] = kept
    return record
