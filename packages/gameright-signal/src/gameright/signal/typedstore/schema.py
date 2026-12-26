from __future__ import annotations


_CLAIM_LABEL = "claimed"


#: The chain's standing components, as the registry's seed
#: (GR #1560's carried set: the deployment updater and the
#: publish door stand in both forms; the staffing derivation
#: and the wake delivery stand in their re-derived forms).
#: A component that lands registers itself in the deployment
#: act; this seed states the set the re-derivation carries.
COMPONENT_SEED: tuple[tuple[str, str, str], ...] = (
    ("journal-store", "store", "the typed store and the movements record it stands beside"),
    ("signal-serve", "process", "the publish endpoint and webhook receiver"),
    ("github-access-token", "credential", "the deployment's GitHub access, held on the journal's host — the chain's reads out to the board (GR #1586)"),
    ("github-webhook", "ingress", "GitHub deliveries — the gateway to GitHub, the board facts' store"),
    ("emit-door", "ingress", "POST /events — the reported-movement door"),
    ("publish-door", "ingress", "POST /events from outside the house (GR #1560 G7)"),
    ("staffing-evaluation", "derivation", "the pool-staffing comparison, over the store at zero GitHub calls"),
    ("board-router", "derivation", "board events matched to desks and holders, as a query over the journal's claim derivation"),
    ("wiring-consumer", "consumer", "the wiring spec's conditions over the journal"),
    ("queue-poller", "ingress", "the GPU queue's movements"),
    ("runtime-poller", "ingress", "the worker runtime's movements"),
    ("board-reconciler", "consumer", "board state read against the chain's record"),
    ("deployment-updater", "process", "landed main carried to the deployment (GR #1560 G3)"),
    ("wake-delivery", "delivery", "delivery rows carried to desks' chats by the platform's addressed delivery"),
    ("signal-page", "surface", "the diagnostic page"),
)


#: The typed store's schema, stated in PostgreSQL's own form
#: (GR #2037): the store stands on PostgreSQL alone — the
#: SQLite form it was first written in stands archived with
#: the journal stores, and this DDL is the primary statement,
#: not a derivation from another dialect's.
_POSTGRES_DDL = (
    """
    CREATE TABLE IF NOT EXISTS typed_issues (
        repo TEXT NOT NULL, number INTEGER NOT NULL,
        title TEXT NOT NULL DEFAULT '', state TEXT NOT NULL DEFAULT 'open',
        labels TEXT NOT NULL DEFAULT '[]', milestone TEXT NOT NULL DEFAULT '',
        updated_at REAL NOT NULL DEFAULT 0,
        body TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (repo, number)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_issue_labels (
        repo TEXT NOT NULL, number INTEGER NOT NULL,
        label TEXT NOT NULL,
        PRIMARY KEY (repo, number, label),
        FOREIGN KEY (repo, number) REFERENCES typed_issues(repo, number)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS typed_issues_repo_number
        ON typed_issues(repo, number)
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_deliveries (
        id BIGSERIAL PRIMARY KEY,
        desk TEXT NOT NULL, chat_id TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '',
        refs TEXT NOT NULL DEFAULT '{}',
        created_at REAL NOT NULL DEFAULT 0, delivered_at REAL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_evaluations (
        id BIGSERIAL PRIMARY KEY,
        component TEXT NOT NULL, at REAL NOT NULL DEFAULT 0,
        outcome TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '',
        dead_letters INTEGER NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_desks (
        desk TEXT PRIMARY KEY, chat_id TEXT NOT NULL DEFAULT ''
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_components (
        name TEXT PRIMARY KEY, kind TEXT NOT NULL DEFAULT '',
        detail TEXT NOT NULL DEFAULT ''
    )
    """,
)


#: The typed open's lock bound (GR #1687, in GR #1685's
#: proven form on the journal side): every lock the open's
#: schema window waits for is waited for at most this long
#: per statement. A window that meets a wedged reader — a
#: transaction left standing open on a typed table — fails
#: its statement inside the bound instead of hanging, and
#: the open retries its window whole up to the attempts
#: below before refusing with
#: :class:`TypedStoreOpenLockTimeout`. The bound is the
#: open's session only; it is lifted before the window
#: commits, so the serving connection carries none of it.
OPEN_LOCK_TIMEOUT_SECONDS = 10.0


OPEN_ATTEMPTS = 3


OPEN_RETRY_PAUSE_SECONDS = 2.0


class TypedStoreOpenLockTimeout(RuntimeError):
    """The typed store's schema could not be stood inside
    the open's stated lock bound (GR #1687): a lock the
    open's window needs stayed held through every bounded
    attempt — the wedged-reader state, named instead of
    waited out. Raised by the open; the caller's supervision
    retries the open whole, and a later open succeeds once
    the holding transaction closes or is cleared."""
