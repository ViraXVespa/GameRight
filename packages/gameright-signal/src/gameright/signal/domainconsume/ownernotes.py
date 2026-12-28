"""The owner notes' homing consumer (GR #2338): the
writer consumer the note leg's first question names.

The serve's intake write lands a note as one
``owner_notes`` row, its home derived from the note's
own marks at the write. This consumer is the row's
road into the repo: it stands on the domain channel
— the write's own notice is its wake — and each cycle
re-reads the standing unhomed rows whole and lands
each at its home through the house's standing GitHub
access (the ``gh`` the desks file with):

- a card home lands as a comment on that card,
  carrying the note whole and its layer address;
- an inbox home lands as a comment on the repo's
  design-inbox issue, which the consumer opens with
  the first note it homes there.

The landing's address is recorded back on the row —
the homed pair, in the write's own transaction form
(``ownerauth.OwnerNotes.mark_homed``). A landing the
platform refuses leaves the row standing and names
the refusal in the cycle's result; the next wake
retries it. No agent pass stands in the path: the
derivation was the whole processing, and this
consumer is its mechanical tail.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field

from ..ownerauth import OwnerNotes
from .notices import DOMAIN, WakeReread

INBOX_TITLE = "Design inbox"


@dataclass
class OwnerHomingResult:
    """One cycle's account: the notes homed, with the
    landings' addresses, and the refusals named."""

    homed: list = field(default_factory=list)
    refused: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


def _run(argv, *, timeout=120):
    """One standing-tool invocation, answered whole —
    the landing consumer's form."""
    proc = subprocess.run(
        argv, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


class OwnerNotesConsumer(WakeReread):
    """Homes the standing owner notes to their repos,
    one cycle per wake on the domain channel."""

    CHANNELS = (DOMAIN,)

    CONNECTION_NAME = "consumer-ownernotes"

    def __init__(self, listener_db, db, *, run=None):
        super().__init__(listener_db, db)
        self._run = run or _run

    def _act(self, notices, dead):
        result = OwnerHomingResult(dead_letters=list(dead))
        rows = OwnerNotes.unhomed(self.db)
        # The candidate read's transaction closes
        # before any platform act runs (the landing
        # consumer's discipline): a subprocess act
        # never stands inside the cycle's reads.
        self.db.commit()
        for row in rows:
            self._home(result, row)
        return result

    def _home(self, result: OwnerHomingResult, row: dict) -> None:
        repo = row["home_repo"]
        body = (f"{row['body']}\n\n— Dropped from the signal page by the "
                f"owner; owner note #{row['id']} in the signal layer, "
                f"homed by the intake consumer (GR #2338).")
        if row["home_kind"] == "card":
            issue = int(row["home_issue"])
        else:
            issue = self._inbox_issue(result, repo, body)
            if issue is None:
                return
        code, out = self._run(
            ["gh", "issue", "comment", str(issue), "--repo", repo,
             "--body", body])
        if code != 0 or not out.startswith("http"):
            result.refused.append(
                f"owner note #{row['id']}: the comment on {repo}#{issue} "
                f"was refused: {out or 'no answer'}")
            return
        OwnerNotes.mark_homed(self.db, int(row["id"]), out.splitlines()[0])
        result.homed.append(
            f"owner note #{row['id']} → {repo}#{issue}: {out.splitlines()[0]}")

    def _inbox_issue(self, result: OwnerHomingResult, repo: str,
                     first_body: str) -> int | None:
        """The repo's design-inbox issue number: the
        standing one, found by its exact title, or one
        opened in this act — its opening body the
        inbox's standing account, the note that opened
        it landing as its first comment by the caller's
        ordinary path."""
        code, out = self._run(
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
        code, out = self._run(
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
