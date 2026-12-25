from __future__ import annotations
from .fold import Fold
from .vocabulary import STALE_AGE_SECONDS, norm_type, served_event, ts_ms, type_class
from .series import default_series, figures
from .workers import serialize_subjects


def order_events(pairs: list) -> list[dict]:
    """(seq, Event) pairs to served dicts in the page's fold
    order: occurred_at, then seq (the order mergeEvents
    stands the page's held set in)."""
    served = [served_event(event, seq) for seq, event in pairs]
    served.sort(key=lambda e: (ts_ms(e.get("occurred_at")),
                               e.get("seq") or 0))
    return served


def _apply_stale(record: dict, ordered: list[dict]) -> None:
    """The stale aging (GR #1365), applied to a built
    record: an open desk worker whose last movement stands
    more than STALE_AGE_SECONDS behind the folded window's
    head moment is marked stale (``stale``, with
    ``staleSince`` its last movement) and leaves the counts'
    worker figure for the ``workersStale`` figure beside
    it. The head moment is the corpus's own latest movement,
    so the mark is a function of the record's contents —
    the same in every form that builds the record over the
    same window. The series and the point read keep the
    structural counts (they answer for a moment, not for
    the present); the aging is the standing record's tense,
    and theirs alone."""
    if not ordered:
        record["counts"]["workersStale"] = 0
        return
    head = max(ts_ms(e.get("occurred_at")) for e in ordered) / 1000.0
    stale = 0
    for w in record["workers"].values():
        if not w.get("open") or w.get("jobHolder"):
            continue
        if w.get("flagStop"):
            # A stopped worker never ages stale (GR #1693):
            # its silence is the named state on its record,
            # not an absence — the stop explains it, and the
            # stale figure counts only the unexplained.
            continue
        if w.get("last") is None:
            continue
        silent = head - ts_ms(w["last"]) / 1000.0 > STALE_AGE_SECONDS
        if w.get("runtimeDead") or \
                (not w.get("runtimeSeen") and silent):
            w["stale"] = True
            w["staleSince"] = w["last"]
            stale += 1
    record["counts"]["workers"] -= stale
    record["counts"]["workersStale"] = stale


def _apply_flag_stops(record: dict) -> None:
    """The flag-stop figure (GR #1693), applied to a built
    record beside the stale aging: an open desk worker
    standing stopped on a flag is not working — its stop is
    a named state on its record — and it is not vanished
    either, so it leaves the counts' worker figure for the
    ``workersFlagStopped`` figure beside it, the way a stale
    worker leaves for ``workersStale``. Like the aging, this
    is the standing record's tense: the series and the point
    read keep the structural counts. A stopped worker never
    also counts as stale (the aging above skips it): one
    worker, one explanation."""
    stopped = 0
    for w in record["workers"].values():
        if w.get("open") and not w.get("jobHolder") \
                and w.get("flagStop"):
            stopped += 1
    record["counts"]["workers"] -= stopped
    record["counts"]["workersFlagStopped"] = stopped


def journal_evidence(ordered: list[dict], total: int | None = None) -> dict:
    """The journal's own intake over the window (GR #1515):
    how much landed, how much of it in the head's trailing
    hour, the latest entry, and the kinds' counts, largest
    first — the account the journal node's face reads, in
    the shape the page's own journalEvidence folds from the
    feed, so the node's state is one fold's output under
    either life. The hour is the corpus's own head's, as
    the stale aging reads it: a function of the record's
    contents, the same in every form that builds the
    record over the same window."""
    if not ordered:
        return {"total": total if total is not None else 0,
                "window": 0, "lastHour": 0, "latest": None,
                "kinds": []}
    head = ordered[-1]
    head_ms = ts_ms(head.get("occurred_at"))
    kinds: dict = {}
    last_hour = 0
    for e in ordered:
        n = norm_type(e.get("type"))
        kinds[n] = kinds.get(n, 0) + 1
        if ts_ms(e.get("occurred_at")) >= head_ms - 3_600_000:
            last_hour += 1
    top = sorted(kinds.items(),
                 key=lambda kv: (-kv[1], kv[0]))[:6]
    return {"total": total if total is not None else len(ordered),
            "window": len(ordered), "lastHour": last_hour,
            "latest": {"type": norm_type(head.get("type")),
                       "at": head.get("occurred_at")},
            "kinds": [{"type": t, "count": c} for t, c in top]}


def build_record(pairs: list, *, now: float, samples: list,
                 subjects_only: bool = False,
                 journal_total: int | None = None) -> dict:
    """The standing state over (seq, Event) pairs: the
    subjects, the triggers' evidence, the counts, the
    journal's own intake — and, unless subjects_only, the
    figures and the default series. ``now`` is the serve's
    moment (epoch seconds); the figures and the series
    read to it."""
    ordered = order_events(pairs)
    fold = Fold()
    for e in ordered:
        fold.add(e)
    fold.finish()
    record = serialize_subjects(fold)
    record["triggers"] = fold.trigger_evidence()
    record["counts"] = fold.counts()
    _apply_flag_stops(record)
    _apply_stale(record, ordered)
    record["windowEvents"] = len(ordered)
    record["journal"] = journal_evidence(ordered, journal_total)
    if not subjects_only:
        now_ms = now * 1000.0
        record["figures"] = figures(ordered, now_ms)
        record["series"] = default_series(ordered, now_ms, samples)
    return record


def bounded_triggers(triggers: dict) -> dict:
    """The triggers' evidence bounded to what any reader
    reads: the latest tracked firing per trigger and repo
    (the only firing the page's fold ever reads —
    triggerFiring takes the latest of a row's firings and
    nothing else), with the webhook and reported reads
    carried whole, as the small scalars they are. The input
    is not mutated; the carried firings are the record's own
    objects."""
    triggers = dict(triggers or {})
    latest: dict = {}
    for f in triggers.get("fired") or []:
        slot = (f.get("key") or "", f.get("repo") or "")
        if slot not in latest or \
                (f.get("at") or 0) >= (latest[slot].get("at") or 0):
            latest[slot] = f
    triggers["fired"] = sorted(
        latest.values(), key=lambda f: f.get("at") or 0)
    return triggers


def diff_records(old: dict, new: dict) -> tuple[dict, dict]:
    """The patch between two state records: the subjects
    whose standing record changed (carried whole), the keys
    that stood in the old record and stand no longer, and
    the triggers' evidence where it moved — bounded to the
    latest firing per trigger and repo (GR #1497): the
    evidence's whole history is the full record's to carry,
    and a patch that re-shipped it on every firing shipped
    the fold, not the delta — the page's read of the
    evidence is the latest firing per row, so the bounded
    form is the whole of what the patch's reader consumes.
    The figures, the counts and the series are not diffed
    — a patch carries them fresh, whole, as the small
    aggregates they are."""
    subjects: dict = {}
    removals: dict = {}
    for section in ("items", "workers", "desks"):
        before = old.get(section) or {}
        after = new.get(section) or {}
        changed = {key: value for key, value in after.items()
                   if before.get(key) != value}
        gone = [key for key in before if key not in after]
        if changed:
            subjects[section] = changed
        if gone:
            removals[section] = gone
    if old.get("gpu") != new.get("gpu"):
        subjects["gpu"] = new["gpu"]
    if old.get("triggers") != new.get("triggers"):
        subjects["triggers"] = bounded_triggers(new["triggers"])
    return subjects, removals


def bounded_record(record: dict) -> dict:
    """The initial view's record: ``record`` bounded to the
    present set, as derived above. The input is not mutated;
    the carried subjects are the record's own objects."""
    workers_all = record.get("workers") or {}
    open_workers = {key: w for key, w in workers_all.items()
                    if w.get("open")}
    items_all = record.get("items") or {}
    keep: set = set()
    for w in open_workers.values():
        keep.update(w.get("items") or [])
    for key, item in items_all.items():
        if item.get("worker") or not item.get("desk"):
            continue
        work = item.get("workLatest")
        if work and type_class(work.get("type")) in (
                "move", "wait", "blocked"):
            keep.add(key)
    items = {key: items_all[key] for key in items_all
             if key in keep}
    desks = {}
    for name, d in (record.get("desks") or {}).items():
        desks[name] = {**d, "workers": [
            key for key in d.get("workers") or []
            if key in open_workers]}
    bounded = dict(record)
    bounded["items"] = items
    bounded["workers"] = open_workers
    bounded["desks"] = desks
    bounded["triggers"] = bounded_triggers(record.get("triggers"))
    return bounded
