from __future__ import annotations
import threading
from .. import privacy, prverdict, statefold
from ..githubadapter import AdapterConfig
from ..tokens import TokenStore
from .journal_handler import JournalHandler
from .receipts import ReceiptLatch, ViewerWindow
from .journal_serve_watch import JournalServeWatch
from .journal_serve_records import JournalServeRecords
from .journal_serve_standing import JournalServeStanding


class JournalServe(JournalServeWatch, JournalServeRecords, JournalServeStanding):
    def __init__(self, journal, tokens: TokenStore, webhook_secret: str, config: AdapterConfig | None = None,
                     view_scope: tuple[str, ...] | None = None,
                     privacy_marks=None, checks_reader=None, holder_reader=None, store=None):
        self.journal = journal; self.tokens = tokens; self.webhook_secret = webhook_secret; self.config = config; self.view_scope = view_scope; self.privacy_marks = privacy_marks; self.checks_reader = checks_reader; self.holder_reader = holder_reader; self.store = store
        self.config = self.config or AdapterConfig()
        # The opt-in view scope (GR #1323): the desk names a
        # viewer may scope its view to, as the deployment
        # declares them — carried on the state form's answers
        # as ``view_scope`` for the viewer to honor. None (the
        # standing default, and the form when no deployment
        # declares one) is the whole house: every desk, every
        # worker. The scope narrows the view only — the record
        # itself is served whole, never filtered; scoping
        # hides, it never gates presence.
        self.view_scope = tuple(self.view_scope) if self.view_scope else None
        self.viewers = ViewerWindow()
        self.refusals = ReceiptLatch()
        # The append signal (GR #1223): every append this endpoint
        # makes wakes the delta gather's waiters. The counter is
        # the signal's whole state — a waiter snapshots it, and a
        # change is the announcement. Appends made by other
        # processes never touch it; a waiter whose wait lapses
        # re-reads and finds them, so the signal is an accelerator,
        # never a gate on correctness.
        self.append_cond = threading.Condition()
        self.append_count = [0]

        # The orphan-finish watch (GR #1419): one LifecycleBook
        # per (desk, worker), built from the journal the handler
        # serves and kept current by this endpoint's own appends
        # (the endpoint is the journal's intake — every reported
        # movement lands here). A worker.finished the book reads
        # as landing with no standing start earns its flag in the
        # act (orphan_finish_event above). A watch that cannot be
        # built stands None and no finish is ever flagged on a
        # guess: the book's silence is a refusal to judge, never
        # a judgment. Appends another process makes to the same
        # journal are not seen by the book; a finish whose worker
        # the book has never seen is re-read against the journal
        # before it is judged, so a stale book flags nothing it
        # has not verified.
        self.watch_lock = threading.Lock()

        self.watch = self._build_watch()

        self.alias_book: dict = self._build_aliases()

        # The viewer samples (GR #1260): every public read notes
        # its viewer count with its moment, and the state form's
        # Users series reads them back (the last sample at or
        # before a point, else the first). Samples older than the
        # feed window plus an hour are pruned on each note — the
        # long series' reach is the window, and the prune keeps
        # the log the window's size, not the deployment's age.
        self.viewer_samples: list = []
        self.samples_lock = threading.Lock()

        # The state cache (GR #1260): a record is a fold of the
        # window, keyed by the journal sequence it stands at. The
        # head record rebuilds when the head moves (or when the
        # cache has stood a minute — the window's edge moves with
        # the clock even when the journal does not); a patch's
        # cursor records are kept beside it, a small dict, so the
        # standing delta costs no fold at all.
        self.state_cache: dict = {"head": None, "record": None, "built": 0.0}
        self.cursor_cache: dict = {}
        self.state_lock = threading.Lock()

        # The journal-composed path (GR #1260's door, GR #1656's
        # form): on the Postgres backend the journal itself
        # composes the standing state from its standing rows —
        # state_record returns it whole, the record and the head
        # it stands at together — and the endpoint serves that
        # record, so the page stands complete from its first
        # call. (The path's first form served the signal_state
        # view's rows; the view stands retired, GR #1656
        # completed by GR #1682.) The fold above remains the
        # serving path on the local backends (SQLite / JSONL)
        # and the parity fixture's judge on every backend.
        self.view_backed = hasattr(self.journal, "state_record")

        # The bounded records the standing answers stand on
        # (GR #1696): a patch is the diff of two bounded
        # records — the reader's cursor's and the head's — so
        # each served head's bounded record is kept beside
        # the answers that serve it, in the cursor cache's
        # own small discipline. A cursor whose bounded record
        # the serve no longer keeps is answered under reset,
        # never a wrong patch: the standing rows hold no past
        # to re-derive it from, and re-folding the log to
        # rebuild it is the form GR #1656 retired.
        self.bounded_cache: dict = {}


    # The privacy censorship (GR #1471): the deployment's
    # derived marks — the repos GitHub reads as private —
    # supplied as a callable returning the current marks
    # (a MarksFile over the deployment's marks file, so a
    # census refresh lands on the next serve). Every read
    # form's answer passes through privacy/'s censorship
    # before it is sent: a marked repo's content strings
    # never leave this process, while its presence, kinds
    # and counts stand. None (no marks file) censors
    # nothing. Unlike the view scope above, this is not the
    # viewer's to honor — it is the server's own act, and
    # it gates exactly what the Author named: content.
    def current_marks(self) -> privacy.PrivacyMarks:
        if self.privacy_marks is None:
            return privacy.EMPTY_MARKS
        return self.privacy_marks()


    def append_and_signal(self, event):
        result = self.journal.append(event)
        with self.append_cond:
            self.append_count[0] += 1
            self.append_cond.notify_all()
        return result


def make_handler(journal, tokens: TokenStore, webhook_secret: str, config: AdapterConfig | None = None,
                 view_scope: tuple[str, ...] | None = None,
                 privacy_marks=None, checks_reader=None, holder_reader=None, store=None):
    serve = JournalServe(journal, tokens, webhook_secret, config, view_scope, privacy_marks, checks_reader, holder_reader, store)
    return type("Handler", (JournalHandler,), {"_serve": serve})
