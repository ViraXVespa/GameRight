from __future__ import annotations

"""  is the readable supply, not state, and no domain table
  holds it. Stated, not skipped silently.
- The launcher's terminal write (``worker_exit``,
  GR #1822) is this side's other worker act, and it is
  not an event: the launcher (``domainlaunch``) holds a
  process the house called, and its observed exit lands
  here so the notice and the twins stand as they do for
  every write. A clean finish writes the close above; a
  death writes its own standing — ``died``, with the
  exit state on the row — distinct from a *reported*
  death (the ``worker.died`` event a surface derives,
  which closes the worker as finished with the manner
  named on its Job): the launcher's death is the house's
  own observation, and its row must stand un-dissolved
  in the current set — the noticing's condition and the
  revival rule read it there — until a revival or a
  desk act resolves it.
"""
from .. import domainwake
from .payload import CLAIMS_CHANNEL, DOMAIN_CHANNEL, claim_payload, domain_payload
from .github_issues import GitHubIssuesWrites
from .github_pulls import GitHubPullWrites
from .wakes import WakeWrites
from .workers import WorkerWrites
from .worker_close import WorkerCloseWrites
from .resources import ResourceWrites
from .worktrees import WorktreeWrites
from .worktree_phases import WorktreePhaseWrites
from .triggers import TriggerWrites
from .wake_discharge import WakeDischargeWrites
from .access import AccessWrites
from .interactions import UserInteractionWrites
from .livestream import LivestreamWrites


class DomainWriter(GitHubIssuesWrites, GitHubPullWrites, WakeWrites, WorkerWrites, WorkerCloseWrites, ResourceWrites, WorktreeWrites, WorktreePhaseWrites, WakeDischargeWrites, TriggerWrites, AccessWrites, UserInteractionWrites, LivestreamWrites):
    """The write side over one Postgres connection. One
    act at a time per writer: each public method is one
    signal's transaction — its writes, its notices fired
    inside the transaction (delivered at commit), and
    the commit itself; a failure rolls the whole act
    back, so a signal lands whole or not at all. The
    connection is the caller's; this module stands no
    store of its own over it (the schema's form,
    ``domainschema.apply_schema``)."""

    def __init__(self, db):
        self.db = db
        self._notices: list[tuple[str, str]] = []

    # -- the act's discipline --

    def _transact(self, body):
        self._notices = []
        try:
            result = body()
            for channel, payload in self._notices:
                self.db.execute(
                    "SELECT record_notice(%s, %s)", (channel, payload))
            self.db.commit()
        except Exception:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the record
            raise
        finally:
            self._notices = []
        return result

    def _note(self, table: str, row_id: int, key: str) -> None:
        self._notices.append(
            (DOMAIN_CHANNEL, domain_payload(table, row_id, key)))

    def _note_claim(self, repo: str, number: int, worker: str,
                    action: str, at: float) -> None:
        self._notices.append(
            (CLAIMS_CHANNEL,
             claim_payload(repo, number, worker, action, at)))

    def _note_wake(self, wake_id: int, key: str) -> None:
        """A wake row's notice, on the wake surface's
        own channel (GR #1855): the row is the record,
        this notice is the wake — fired here, inside
        the occasioning write's transaction, delivered
        at its commit like every notice this side
        fires."""
        self._notices.append(
            (domainwake.WAKE_CHANNEL,
             domainwake.wake_payload(wake_id, key)))

    # -- the GitHub ingress --


    # -- the per-surface writers --


    # -- the Resource Monitor's writers --


    # -- trigger firings: the receipts rule's home (GR #1769) --------
