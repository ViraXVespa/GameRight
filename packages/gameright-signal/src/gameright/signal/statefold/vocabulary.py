from __future__ import annotations
import re
from datetime import datetime, timezone
from ..envelope import Event
from ..lines import served_fields


STATE_ENVELOPE = "signaling-state/1"


#: The firing outcomes the standing triggers evidence tracks
#: (GR #1728, the receipts rule): the failed ones — refused
#: (the firing could not run or was refused) and failed (the
#: firing ran and errored). A successful firing's receipt
#: (delivered, quiet, latched — and a receipt naming no
#: outcome, which reads as delivered) stands in the journal
#: as history and folds into no standing evidence: the
#: tracked population is the actionable one. The state
#: view's fired leg carries the same pair in its own form.
TRACKED_FIRING_OUTCOMES = frozenset({"refused", "failed"})


# The monitors' derived windows (the derivation on #1260's
# face): the default series reads the last 10 minutes — 41
# points at 15-second spacing, the span the page's own code
# already padded a young window to — and the expansion reads
# the standing 24-hour window as 97 points at 15-minute
# spacing.
DEFAULT_SERIES_SPAN_MS = 10 * 60 * 1000


DEFAULT_SERIES_POINTS = 41


LONG_SERIES_SPAN_MS = 24 * 60 * 60 * 1000


LONG_SERIES_POINTS = 97


FIG_HOUR_MS = 60 * 60 * 1000


FIG_DAY_MS = 24 * FIG_HOUR_MS


#: The stale age (GR #1365): an open desk worker whose last
#: movement stands more than this many seconds behind the
#: record's head moment — the latest movement the folded
#: window carries — no longer counts as running. It stands
#: in the record marked stale, visibly aged on the page,
#: and the counts carry it beside the running figure
#: (``workersStale``), never inside it. The weighing: the
#: longest silence a live seat in the journal has shown
#: between its own movements is some forty minutes
#: (measured over the 2026-12-19 window, seat by seat);
#: two hours stands three times that, and the witness
#: finding's entries stood nine to eleven hours. A shorter
#: age would age real work mid-flight; a longer one repeats
#: the finding. The age is the count's backstop, not a
#: verdict on the seat: the workerset family's flag (GR
#: #1285, its grace minutes with the runtime's own record
#: behind it) remains the reconciliation path for the entry
#: itself, and a movement landing on a stale worker un-ages
#: it in the next record — the mark is a read of the
#: present, never a sentence on the past.
STALE_AGE_SECONDS = 7200.0


#: The movement figures' counted kinds, in the page's own
#: order (FIG_KINDS in the page): each entry is the list of
#: normalized types the figure counts.
FIG_KIND_TYPES = (
    ("issue opened",),
    ("pr opened",),
    ("pr merged",),
    ("worker started",),
    ("worker finished",),
)


def served_event(event: Event, seq: int | None = None) -> dict:
    """One event as a served item: the envelope's fields, with
    the derivation's viewer-line fields standing in place of
    the stored authored field. An item that carries a line
    carries ``line`` and ``line_source``; an item that carries
    none carries neither — the stored envelope's bare ``line``
    field (the authored input, empty for most events) is an
    intake shape, not a served one. Where the serving read
    knows the event's journal sequence it rides as ``seq`` —
    the cursor the delta gather stands on (GR #1223); a read
    that cannot name one (the tail route's shape is its own)
    serves none."""
    data = event.to_dict()
    fields = served_fields(event)
    if fields:
        data.update(fields)
    else:
        data.pop("line", None)
    if not data.get("label"):
        data.pop("label", None)
    if not data.get("phase"):
        data.pop("phase", None)
    if not data.get("door"):
        data.pop("door", None)
    if seq is not None:
        data["seq"] = seq
    return data


def ts_ms(value) -> float:
    """The page's tsMs: epoch seconds become milliseconds; an
    ISO string parses; an unparseable value is 0."""
    if isinstance(value, bool):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value) * 1000.0
    if isinstance(value, str):
        text = value.strip()
        try:
            parsed = datetime.fromisoformat(
                text.replace("Z", "+00:00") if text.endswith("Z") else text)
        except ValueError:
            return 0.0
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.timestamp() * 1000.0
    return 0.0


def norm_type(t) -> str:
    """The page's normType: lowercased, dot/underscore runs
    become spaces, and a leading "gpu " (the channel's prefix,
    not the movement's) reads past."""
    n = re.sub(r"[._]+", " ", str(t or "").lower()).strip()
    if n.startswith("gpu "):
        n = n[4:]
    return n


_MOVING = {"claim taken", "worker started", "pr opened",
           "pr updated", "job started", "issue opened",
           "issue reopened", "author commented",
           "principal commented", "comment created"}


_WAITING = {"job queued", "pr green", "gate changed",
            "question deadline", "stall"}


_BLOCKED = {"ci red", "pr ci red", "pr conflicted",
            "worker died", "flag raised", "duplicate detected",
            "proofless closure", "system unhealthy",
            "worker flag stopped"}


_TERMINAL = {"pr merged", "pr closed", "worker finished",
             "worker departed",
             "job finished", "job failed", "job retracted",
             "issue closed"}


#: A departure closes the same lifecycle a finish closes.
#: The stored kind stays ``worker departed``.
_WORKER_CLOSE = frozenset({"worker finished", "worker departed"})


_COMMENTS = {"comment created", "author commented",
             "principal commented"}


def type_class(t) -> str:
    n = norm_type(t)
    if n in _MOVING:
        return "move"
    if n in _WAITING:
        return "wait"
    if n in _BLOCKED:
        return "blocked"
    if n in _TERMINAL:
        return "terminal"
    if n == "claim released":
        return "released"
    return "move"
