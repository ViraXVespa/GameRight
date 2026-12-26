from __future__ import annotations
from dataclasses import dataclass


#: The channel appends NOTIFY on — one channel per journal.
NOTIFY_CHANNEL = "gameright_journal"


#: The advisory lock serializing appends to one journal, held for
#: the append transaction only (the #983 cure, in Postgres form).
APPEND_LOCK_KEY = 0x47524A4E  # "GRJN"


#: The connection supervision's stated bound (GR #1535): a lost
#: connection the store cannot re-establish within this span of
#: its first failure ends recovery — the store declares the
#: connection lost, and a serve standing on the store ends with
#: it, so the deployment's restart-on-failure supervision can
#: do its one job. Inside the bound, re-establishment retries
#: on the bounded backoff below.
RECOVERY_BOUND_SECONDS = 120.0


#: The backoff's shape: the first retry waits this long, each
#: later wait doubles, and no wait exceeds the cap — and no
#: wait runs past the bound.
RECOVERY_BACKOFF_START = 0.5


RECOVERY_BACKOFF_CAP = 15.0


#: One re-establishment attempt's own bound: a connect that
#: cannot answer inside it is a failed attempt, not a wait.
RECOVERY_CONNECT_TIMEOUT = 5


class JournalConnectionLost(RuntimeError):
    """The journal's connection was lost and could not be
    re-established inside its stated bound (GR #1535). Raised
    by every store operation once the bound is exhausted: the
    store's answer is a refusal with the reason named, never a
    silent hang — and the serve standing on the store reads
    the same state through ``connection_fatal`` and ends, so
    its supervision restarts it."""


#: The journal schema's form, as the database itself records
#: it (GR #1685): the open's one-time migrations — the dedupe
#: index, the events indexes, the census trigger's statement
#: — run only while the form recorded in the database's
#: ``journal_schema_form`` row stands behind this build's,
#: and the open that runs them writes the row. An ordinary
#: open on a standing deployment reads the form and the
#: objects' standing from the catalogs and requests no lock
#: on the events table past a reader's. Bump this when a
#: migration's own form changes.
#:
#: Form 2 (GR #1690) adds the occurred-at index the journal
#: panel's hour counts off, and the standing prime: the
#: migration derives the page's rows from the log once,
#: where they were never derived — the form's standing
#: check therefore also reads the prime's completion
#: record, and an already-primed deployment's open stamps
#: nothing and replays nothing.
SCHEMA_FORM = 2


#: The open's lock bound (GR #1685): every lock an open's
#: schema section waits for is waited for at most this long
#: per statement. A migration window that meets a wedged
#: reader — a transaction left standing open on the events
#: table — fails its statement inside the bound instead of
#: hanging, and the open retries its schema section whole
#: up to the attempts below before refusing with
#: :class:`JournalOpenLockTimeout`. The bound is the open's
#: session only; it is lifted before the open commits, so
#: the serving connection carries none of it.
OPEN_LOCK_TIMEOUT_SECONDS = 10.0


OPEN_ATTEMPTS = 3


OPEN_RETRY_PAUSE_SECONDS = 2.0


class JournalOpenLockTimeout(RuntimeError):
    """The journal's schema could not be stood inside the
    open's stated lock bound (GR #1685): a lock the open's
    migration window needs stayed held through every bounded
    attempt — the wedged-reader state, named instead of
    waited out. Raised by the open; the caller's supervision
    retries the open whole, and a later open succeeds once
    the holding transaction closes or is cleared."""


#: The viewer samples as the jsonb the state functions read:
#: the standing samples from a floor (%s), in noted order.
_SAMPLES_JSON_SQL = (
    "(SELECT coalesce(jsonb_agg(jsonb_build_object("
    "'at', at, 'viewers', viewers) ORDER BY id), '[]'::jsonb) "
    "FROM viewer_samples WHERE at >= %s)"
)


@dataclass
class AppendNotice:
    """One NOTIFY payload, parsed: the appended row's identity."""

    seq: int
    event_id: str
    type: str


def _driver():
    try:
        import psycopg
    except ImportError as exc:  # pragma: no cover - the extra is the cure
        raise RuntimeError(
            "the Postgres journal backend needs the psycopg driver — install "
            "the postgres extra: pip install 'gameright-signal[postgres]'"
        ) from exc
    return psycopg
