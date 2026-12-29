from __future__ import annotations
import threading
from .. import privacy, statevocabulary
from ..envelope import Event, make_event


# The one served shape (statevocabulary.served_event): the envelope's
# fields with the line derivation's fields standing in place of
# the stored authored field, and the journal sequence riding as
# ``seq`` where the serving read knows it.
_served_event = statevocabulary.served_event


def _claims_answer(journal) -> tuple[list, dict]:
    """The composed claims read (GR #1729): the journal's
    standing claims, answered from the claim derivation
    in one response — the derivation at the source,
    shipped whole. The claims are the projection's rows
    (the append that triggers the work effects them;
    claiming/), not a window of the log folded at read
    time: there is no scan and no window, so no claim
    stands beyond the read's span. The span states the
    seq the derivation stands through — the journal's
    head as read — and how many claims stand, so an
    answer can be checked against its own numbers. A
    store that raises on the read propagates: the route
    answers the refusal named, never a partial
    composition."""
    claims = journal.standing_claims()
    span = {
        "derived_through": journal.count(),
        "standing_claims": len(claims),
    }
    return claims, span


FEED_ENVELOPE = "signaling-journal/1"


FEED_WINDOW_SECONDS = 24 * 60 * 60


#: The origin the house's page is served from — the CORS
#: origin both compositions answer their page reads with
#: (GR #1837: a plain URL under a plain name, shared by
#: both handlers; it carried a feed-era name while only
#: the feed's handler spent it).
PAGE_ORIGIN = "https://viraxvespa.github.io"


VIEWER_WINDOW_SECONDS = 60.0


#: The trigger-firing event type (GR #1173): a trigger in the
#: signaling chain reports its own failed firing under this
#: type — its identity in ``refs["trigger"]``, its outcome in
#: ``refs["outcome"]`` (refused | failed, the tracked
#: population under the receipts rule, GR #1728: a successful
#: firing — delivered, quiet, latched — writes no receipt; its
#: trace is db history), a short plain statement in
#: ``refs["detail"]`` where one adds anything, and a
#: plain-language summary naming the act. The census of
#: triggers and this form stand in design/signal.md; the board's
#: triggers view folds these events beside each trigger's
#: payload events.
TRIGGER_FIRED = "trigger.fired"


#: The firing outcomes the journal tracks (GR #1728): the
#: failed ones. A firing that ran and errored (failed) or
#: could not run / was refused (refused) is actionable, and
#: its record stands; a firing that completed its action
#: (delivered, quiet, latched) stands untracked.
TRACKED_FIRING_OUTCOMES = ("refused", "failed")


#: How long a webhook receipt latches per key (GR #1173):
#: inside the hour, further receipts under the same key are
#: counted, not recorded; the count rides the next receipt's
#: detail. Refusals latch per reason.
WEBHOOK_RECEIPT_LATCH_SECONDS = 3600.0


class ReceiptLatch:
    """Per-key latching for the webhook intake's receipts.

    A key earns one recorded receipt per latch window;
    receipts inside the window increment a counter the next
    receipt carries. The latch lives in process memory —
    a restart re-earns one receipt per key, which the
    receipt's hour-bucketed source key makes a duplicate the
    store itself refuses, so the latch holds across restarts
    in effect.
    """

    def __init__(self, window: float = WEBHOOK_RECEIPT_LATCH_SECONDS):
        self._window = float(window)
        self._seen: dict[str, list] = {}
        self._lock = threading.Lock()

    def earn(self, key: str, now: float) -> int | None:
        """Register a receipt under ``key`` at ``now``. Returns
        the count suppressed since the last earned receipt when
        this one earns a receipt, or None when it stands inside
        the standing receipt's window."""
        with self._lock:
            entry = self._seen.get(key)
            if entry is not None and now - entry[0] < self._window:
                entry[1] += 1
                return None
            suppressed = entry[1] if entry is not None else 0
            self._seen[key] = [now, 0]
            return suppressed


#: The orphan-finish flag's event type (GR #1419): a
#: ``worker.finished`` that lands with no standing start
#: under its key — mis-keyed away from its own start, a
#: duplicate of a finish already recorded, or an orphan
#: with no start anywhere — is flagged in the journal in
#: the act, by the intake that accepted it. The finish
#: itself stands as published (a refusal would strand the
#: publisher's outbox on an event the journal has already
#: judged); the flag is what makes the orphan visible
#: instead of silent. Its refs carry the worker, the
#: finish's item key, the failure's form, and the finish's
#: own journal sequence; its source key is the finish's
#: event id, so the flag dedupes with its finish.
ORPHAN_FINISH = "worker.orphan_finish"


def orphan_finish_event(finish: Event, *, form: str, finish_seq: int,
                        desk: str, now: float) -> Event:
    """One ``worker.orphan_finish`` flag for a finish that
    landed with no standing start (GR #1419)."""
    key = (finish.refs or {}).get("issue_ref") or ""
    return make_event(
        ORPHAN_FINISH,
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=f"worker-orphan-finish:{finish.event_id}",
        source_record={"worker": finish.worker, "desk": desk,
                       "issue_ref": key, "form": form,
                       "finish_seq": finish_seq,
                       "finish_source_key": finish.source_key},
        ingress="endpoint",
        sub_contact=desk,
        worker=finish.worker,
        refs={"issue_ref": key, "form": form,
              "finish_seq": finish_seq},
        summary=(f"Worker {finish.worker}: a finish landed on "
                 f"{key or 'no item'} with no standing start "
                 f"({form}) — flagged in the act (GR #1419)."),
    )


def alias_finish_event(*, desk: str, emitted: str, canonical: str,
                       item_key: str, started_at: float,
                       now: float) -> Event:
    """One derived ``worker.finished`` closing a standing
    lifecycle that an alias name opened (GR #1539): when an
    ingest binds a desk-emitted name to its worker's runtime
    id, the name's own standing starts under that name do not
    dissolve on their own — this finish lands on each, in the
    act, so the worker stands once."""
    refs: dict = {"alias_of": canonical, "form": "alias-binding"}
    if item_key.startswith("job:"):
        refs["job_id"] = item_key[4:]
    elif item_key:
        refs["issue_ref"] = item_key
    return make_event(
        "worker.finished",
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=(f"worker-alias-finish:{desk}:{emitted}:"
                    f"{item_key}:{int(started_at or 0)}"),
        source_record={"worker": emitted, "alias_of": canonical,
                       "desk": desk, "issue_ref": item_key,
                       "form": "alias-binding"},
        ingress="endpoint",
        sub_contact=desk,
        worker=emitted,
        refs=refs,
        summary=(f"Worker {emitted}: a standing start under this "
                 f"name closes in the act — the name is an alias "
                 f"of {canonical} (GR #1539)."),
    )


def webhook_receipt(*, outcome: str, detail: str, summary: str,
                    source_key: str, repo: str = "",
                    now: float) -> Event:
    """One ``trigger.fired`` receipt for the webhook intake
    (GR #1173): the intake reporting its own failed firing, in
    the census's stated form — the receipts rule's tracked
    population (GR #1728). The intake's callers pass only the
    failure outcomes; a successful firing earns no receipt."""
    return make_event(
        TRIGGER_FIRED,
        occurred_at=now,
        observed_at=now,
        provenance="reported",
        source_key=source_key,
        source_record={"trigger": "webhook", "outcome": outcome,
                       "detail": detail, "repo": repo},
        ingress="github-webhook",
        repo=repo,
        refs={"trigger": "webhook", "outcome": outcome,
              "detail": detail},
        summary=summary,
    )


class ViewerWindow:
    """Who is watching the feed, stated as pollers inside a
    window (the #951 stated form in the module docstring).

    Each feed read notes its viewer identity with the read's
    moment; the count is the distinct identities whose last
    read stands inside the trailing window. The set lives in
    process memory beside the handler — a deployment restart
    restarts the count, which the window's own span (a minute)
    makes a small lie for at most a minute. Only the count is
    ever served; identities are never recorded or returned.
    """

    def __init__(self, window: float = VIEWER_WINDOW_SECONDS):
        self._window = float(window)
        self._seen: dict[str, float] = {}
        self._lock = threading.Lock()

    def note(self, identity: str, now: float) -> int:
        """Record a read by ``identity`` at ``now``; return the
        count of distinct identities inside the window, this
        read included."""
        with self._lock:
            self._seen[identity] = now
            lapsed = [key for key, at in self._seen.items()
                      if now - at >= self._window]
            for key in lapsed:
                del self._seen[key]
            return len(self._seen)

    def count(self, now: float) -> int:
        """The count as it stands at ``now``, without a read."""
        with self._lock:
            return sum(1 for at in self._seen.values()
                       if now - at < self._window)
