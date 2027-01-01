from __future__ import annotations

import json
import subprocess
import threading
from dataclasses import dataclass, field

from ..domainwrite import DOMAIN_CHANNEL
from ..ownerauth import OwnerNotes
from .domain_serve_ear import start_ear

INBOX_TITLE = "Design inbox"


@dataclass
class OwnerHomingResult:
    """One homing cycle's account: the notes homed,
    with the landings' addresses, and the refusals
    named. (The consumer form's record carried the
    wake's dead letters beside these; the estate ear
    gathers no letters — its notices are triggers,
    their payloads unread — so no letter can stand
    in an estate cycle's record.)"""

    homed: list = field(default_factory=list)
    refused: list = field(default_factory=list)


def _run(argv, *, timeout=120):
    """One standing-tool invocation, answered whole —
    the landing consumer's form."""
    proc = subprocess.run(
        argv, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


class DomainServeOwnerNotes:
    """The owner notes' homing cycle in the serve's
    estate (GR #3040, leg 7 — the owner notes
    consumer's cycle, GR #2338, re-homed on the
    Author's ruling: the landed consumer class
    deleted, its cycle implemented beside the
    database).

    The serve's intake write lands a note as one
    ``owner_notes`` row, its home derived from the
    note's own marks at the write, and fires the
    domain notice inside its transaction. This cycle
    is the row's road into the repo: it stands on the
    domain channel — the write's own notice is its
    wake — and each cycle re-reads the standing
    unhomed rows whole and lands each at its home
    through the house's standing GitHub access (the
    ``gh`` the desks file with, standing on the
    serve's host as it stood on the consumer's):

    - a card home lands as a comment on that card,
      carrying the note whole and its layer address;
    - an inbox home lands as a comment on the repo's
      design-inbox issue, which the cycle opens with
      the first note it homes there.

    The landing's address is recorded back on the
    row — the homed pair, in the write's own
    transaction form (``ownerauth.OwnerNotes.
    mark_homed``). A landing the platform refuses
    leaves the row standing and names the refusal in
    the cycle's result; the next wake retries it. No
    agent pass stands in the path: the derivation was
    the whole processing, and this cycle is its
    mechanical tail.

    The estate's mapping of the consumer's
    discipline: the candidate read runs on the
    serve's write connection under the write lock and
    its transaction closes before any platform act
    runs — a subprocess act never stands inside the
    cycle's reads, and never inside the write lock
    either: each note's platform act runs unlocked,
    and its mark_homed takes the lock for its own
    transaction alone. The ear is the estate's
    (domain_serve_ear): its own connection, the
    stand-up re-read at its stand, no cadence under
    it."""

    def derive_ownernotes_cycle(self, *, run=None) -> OwnerHomingResult:
        """One homing cycle: the standing unhomed
        notes re-read, and each landed at its home.
        ``run`` is the platform act's seam — the
        suite's injected runner in the consumer
        specimens' form; the standing cycle rides
        the host's ``gh``. Returns the cycle's
        record."""
        run = run or _run
        result = OwnerHomingResult()
        with self._write_lock:
            rows = OwnerNotes.unhomed(self._write_db)
            # The candidate read's transaction closes
            # before any platform act runs (the landing
            # consumer's discipline): a subprocess act
            # never stands inside the cycle's reads.
            self._write_db.commit()
        for row in rows:
            self._home(result, row, run)
        return result

    def _home(self, result: OwnerHomingResult, row: dict,
              run) -> None:
        repo = row["home_repo"]
        body = (f"{row['body']}\n\n— Dropped from the signal page by the "
                f"owner; owner note #{row['id']} in the signal layer, "
                f"homed by the intake consumer (GR #2338).")
        if row["home_kind"] == "card":
            issue = int(row["home_issue"])
        else:
            issue = self._inbox_issue(result, repo, run)
            if issue is None:
                return
        code, out = run(
            ["gh", "issue", "comment", str(issue), "--repo", repo,
             "--body", body])
        if code != 0 or not out.startswith("http"):
            result.refused.append(
                f"owner note #{row['id']}: the comment on {repo}#{issue} "
                f"was refused: {out or 'no answer'}")
            return
        with self._write_lock:
            OwnerNotes.mark_homed(
                self._write_db, int(row["id"]), out.splitlines()[0])
        result.homed.append(
            f"owner note #{row['id']} → {repo}#{issue}: {out.splitlines()[0]}")

    def _inbox_issue(self, result: OwnerHomingResult, repo: str,
                     run) -> int | None:
        """The repo's design-inbox issue number: the
        standing one, found by its exact title, or one
        opened in this act — its opening body the
        inbox's standing account, the note that opened
        it landing as its first comment by the caller's
        ordinary path."""
        code, out = run(
            ["gh", "issue", "list", "--repo", repo, "--state", "open",
             "--search", f'in:title "{INBOX_TITLE}"',
             "--json", "number,title", "--limit", "10"])
        if code == 0:
            try:
                for item in json.loads(out or "[]"):
                    if item.get("title") == INBOX_TITLE:
                        return int(item["number"])
            except (ValueError, TypeError, KeyError):
                pass
        code, out = run(
            ["gh", "issue", "create", "--repo", repo, "--title", INBOX_TITLE,
             "--body", "The repo's design inbox: the owner's design notes, "
                       "dropped from the signal page under her login and "
                       "homed here by the intake consumer (GR #2338). Each "
                       "note stands as its own comment, whole."])
        if code != 0 or "/issues/" not in out:
            result.refused.append(
                f"the design inbox on {repo} could not be opened: "
                f"{out or 'no answer'}")
            return None
        return int(out.rstrip().rsplit("/issues/", 1)[1])

    def start_ownernotes_cycle(self, stop: threading.Event) -> None:
        """The homing cycle's standing ear: the domain
        channel, a stand-up cycle before the wait, and
        a cycle on every notice the channel gathers
        (domain_serve_ear's form)."""
        self._ownernotes_thread = start_ear(
            self, stop, name="signal-ownernotes-cycle",
            application_name="serve-ownernotes",
            channels=(DOMAIN_CHANNEL,),
            cycle=self.derive_ownernotes_cycle)
