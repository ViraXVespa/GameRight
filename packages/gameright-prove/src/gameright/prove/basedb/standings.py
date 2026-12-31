"""The standings derivation (GR #2968): each entry's standing
in the weekly consolidation act's terms, derived from the
baselines database's rows — the office's judgement read, which
GR #2809's charter amendment names as the act's read from this
build's landing: the rows carry each item's standing (within
claim, carried, judged, over), and the firing judges from
those rows instead of re-deriving from the file population.

The derivation's terms, as stated on GR #2968 for the SQL
Design desk's verdict:

- A raise stands **carried** when its reason is one of the
  landing acts' carry reasons — the composition act's
  (GR #2932) or the reconcile act's (GR #2967), the standing
  strings the landing acts write into the entries' raises —
  and no later record has judged it. The records are
  immutable, so the carry reasons a derivation must recognise
  are the strings that stand written; a new carry form is a
  deliberate addition here, never a silent one.
- A carried raise stands **judged** when a later chain record
  for the entry — one that succeeds the carrying record,
  through merges as through a line — states a figure at or
  beyond the carried figure under any other reason. That
  record is the judgement (in the standing course, the weekly
  act's bank in its save; the derivation reads the form, not
  the author). The pair (carried, judged) reads on the latest
  carry alone: a carry standing reads carried and not judged;
  a carry judged, with none standing after it, reads judged.
- The firing's classification of a measured item reads from
  the item's row: a carried raise still standing is the act's
  intake, **carried**, whatever the measure restates; a
  measure at or under the claimed figure is **within claim**;
  a measure above the claimed figure and above any carried
  figure is **over** — the act's to decide in its pass. An
  item whose carry stands judged and against which nothing
  new stands reads **judged**: the recorded state is the
  act's own judgement, standing.

The derivation stands as a view in basedb's schema module
(standings, beside fold_heads and fold_entries), on the SQL
Design desk's verdict on GR #2968 — the weekly act reads the
one derivation the database states. This module is the
derivation in prove code over the rows' records: the parity
oracle the view is judged against, byte-for-byte over the
whole population, in the specimens — a test's proper office,
not a second production read. The fold it reads over is
basedb's own (the views', through load_records' landed set);
nothing here re-derives the fold.
"""

from __future__ import annotations

from ..baselinerecords.fold import _claim_weight, _entry_key_of, fold_records
from ..baselinerecords.record import is_claim, record_digest
from . import store as _store

#: The landing acts' carry reasons, as they stand written in
#: the entries' raises: the composition act's
#: CHAINING_CARRY_REASON (gameright.core.watchact.
#: composeperform, GR #2932) and the reconcile act's
#: REDERIVE_CARRY_REASON (gameright.core.watchact.defaults,
#: GR #2967). A raise carrying either reason is a carry to
#: the weekly consolidation act, recorded at a landing, not
#: a judgement.
CARRY_REASONS = (
    "carried at landing to the weekly consolidation act: "
    "growth beyond the landing's recorded claims, recorded "
    "by the composition act — the weekly act judges the growth",
    "carried at landing to the weekly consolidation act: "
    "growth beyond the landing's recorded claims, recorded "
    "by the reconcile act — the weekly act judges the growth",
)


def _own_raises(record: dict, predecessors: list[dict]) -> list[dict]:
    """The raise elements a record's own decision added: its
    entry's raises beyond the longest history any one
    predecessor's entry shares as a prefix — the entries
    carry the shared history plus their own decision, so the
    decision is the suffix no predecessor states. A record
    with no entry (a remove) decides the discharge itself and
    carries no raises."""
    entry = record.get("entry")
    if not isinstance(entry, dict):
        return []
    raises = entry.get("raises") or []
    shared = 0
    for pred in predecessors:
        pred_entry = pred.get("entry")
        if not isinstance(pred_entry, dict):
            continue
        pred_raises = pred_entry.get("raises") or []
        n = 0
        while (
            n < len(raises)
            and n < len(pred_raises)
            and raises[n] == pred_raises[n]
        ):
            n += 1
        shared = max(shared, n)
    return raises[shared:]


def _walk(
    record: dict, by_digest: dict[str, dict]
) -> list[tuple[dict, list[dict]]]:
    """[(record, its own raises)] from the chain's root to
    the given record, in chain order: every ancestor first
    (a merge's sides in digest order, each stated once), the
    record itself last."""
    order: list[tuple[dict, list[dict]]] = []
    seen: set[str] = set()

    def visit(rec: dict) -> None:
        digest = record_digest(rec)
        if digest in seen:
            return
        seen.add(digest)
        preds = [
            by_digest[after]
            for after in rec.get("after") or []
            if after in by_digest
        ]
        for pred in sorted(preds, key=record_digest):
            visit(pred)
        order.append((rec, _own_raises(rec, preds)))

    visit(record)
    return order


def _carry_state(
    record: dict, by_digest: dict[str, dict]
) -> tuple[int | None, str | None, bool]:
    """(carried_to, carried_issue, judged) over one entry's
    effective record — the chain's head, or the governing
    claim where one stands: the walk's carries and judgements
    in chain order. A carry is judged by a later record's own
    raise at or beyond the carried figure under any other
    reason, or by a later record that discharges the entry
    (a remove: the entry the carry stood on is gone, and the
    discharge is the recorded decision over it)."""
    carried_to: int | None = None
    carried_issue: str | None = None
    judged = False
    for rec, own in _walk(record, by_digest):
        if rec.get("entry") is None and rec.get("kind") == "remove":
            if carried_to is not None:
                judged = True
                carried_to = None
                carried_issue = None
            continue
        for raise_ in own:
            to = raise_.get("to")
            if not isinstance(to, int):
                continue
            if raise_.get("reason") in CARRY_REASONS:
                carried_to = to
                carried_issue = raise_.get("issue")
                judged = False
            elif carried_to is not None and to >= carried_to:
                judged = True
                carried_to = None
                carried_issue = None
    return carried_to, carried_issue, judged


def derive(records: list[tuple[str, dict]], baseline: str) -> list[dict]:
    """The standings over one baseline's records, in the
    fold's payload order: one row per entry the fold states
    (plus an entry a discharge claim removes, stated with no
    figures), each {baseline, key_kind, key_name,
    standing_figure, claimed_figure, carried_to,
    carried_issue, judged}. Figures are the fold's judged
    weight (a dupe entry's path count, else its bytes); a
    figure stands None where the entry carries neither. The
    fold's own problems (a fork, a cycle, a stray chain, a
    claim conflict) are the caller's to refuse on first —
    this derivation states standings only over a fold that
    stands."""
    by_digest: dict[str, dict] = {}
    claims: dict[tuple[str, str], list[dict]] = {}
    chain: dict[tuple[str, str], list[dict]] = {}
    for _filename, record in records:
        digest = record_digest(record)
        by_digest[digest] = record
        key = _entry_key_of(record["key"])
        if is_claim(record):
            claims.setdefault(key, []).append(record)
        else:
            chain.setdefault(key, []).append(record)
    payload, heads, problem = fold_records(records, source=baseline)
    if problem:
        return []
    rows: list[dict] = []
    stated = set()
    for entry in payload:
        kind = next(name for name in ("path", "dupe", "component") if name in entry)
        key = (kind, entry[kind])
        stated.add(key)
        head_digest = heads.get(key)
        effective = by_digest.get(head_digest) if head_digest else None
        # The governing claim, where one stands, is the
        # effective record: its entry is the payload's, and
        # its raises are the latest history the entry carries.
        standing_claims = [
            claim
            for claim in claims.get(key, [])
            if claim.get("entry") is not None
        ]
        if standing_claims:
            best = max(
                standing_claims,
                key=lambda claim: (
                    _claim_weight(key, claim.get("entry")),
                    record_digest(claim),
                ),
            )
            if best.get("entry") == entry:
                effective = best
        carried_to = carried_issue = None
        judged = False
        if effective is not None:
            carried_to, carried_issue, judged = _carry_state(
                effective, by_digest
            )
        rows.append(
            {
                "baseline": baseline,
                "key_kind": kind,
                "key_name": entry[kind],
                "standing_figure": (
                    _claim_weight(
                        key, by_digest[head_digest].get("entry")
                    )
                    if head_digest
                    and by_digest.get(head_digest)
                    and isinstance(
                        by_digest[head_digest].get("entry"), dict
                    )
                    else None
                ),
                "claimed_figure": _claim_weight(key, entry),
                "carried_to": carried_to,
                "carried_issue": carried_issue,
                "judged": judged,
            }
        )
    # Entries a discharge claim removes stand in no payload;
    # the act still reads them (their carry state is the
    # record of what the discharge decided over).
    for key, entry_claims in sorted(claims.items()):
        if key in stated:
            continue
        if any(claim.get("entry") is not None for claim in entry_claims):
            continue
        discharge = max(entry_claims, key=record_digest)
        carried_to = carried_issue = None
        judged = False
        head_digest = heads.get(key)
        if head_digest and by_digest.get(head_digest):
            carried_to, carried_issue, judged = _carry_state(
                by_digest[head_digest], by_digest
            )
        if carried_to is not None:
            # The discharge is the recorded decision over
            # the entry the carry stood on: the carry stands
            # judged by it, and nothing carries further.
            judged = True
            carried_to = None
            carried_issue = None
        rows.append(
            {
                "baseline": baseline,
                "key_kind": key[0],
                "key_name": key[1],
                "standing_figure": None,
                "claimed_figure": None,
                "carried_to": carried_to,
                "carried_issue": carried_issue,
                "judged": judged,
            }
        )
    return rows


def standings_for_baseline(
    conn, repo: str, baseline: str, contexts: tuple[str, ...] = ("landed",)
) -> list[dict]:
    """The standings over a repo schema's rows for one
    baseline: the records read whole from their rows (the
    landed chains; the claims of the named contexts — a
    firing reads the standing population under 'landed'
    alone, a tree's read adds its own context's claims, as
    the fold reads them), the derivation over them."""
    records = _store.load_records(conn, repo, baseline, list(contexts))
    return derive(records, baseline)


def classify(standing: dict, measured: int | None) -> str:
    """The firing's term for one item, from its standing row
    and the act's own measure: a carried raise still standing
    is the act's intake — "carried"; a measure at or under
    the claimed figure — "within claim"; a measure above the
    claimed figure and above any carried figure — "over"; an
    item against which nothing stands but a judged carry —
    "judged". With no measure the row's recorded state
    answers in the same terms (a standing carry reads
    "carried", a judged one "judged", the rest "within
    claim" — nothing stands over the item on the record)."""
    if standing.get("carried_to") is not None:
        return "carried"
    if measured is not None:
        claimed = standing.get("claimed_figure")
        if claimed is not None and measured > claimed:
            return "over"
        return "within claim"
    if standing.get("judged"):
        return "judged"
    return "within claim"
