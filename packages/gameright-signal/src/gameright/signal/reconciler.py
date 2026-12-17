"""The reconciler (plan §3.11): the system's own watchdog.

Periodically — and on router restart — the reconciler replays the
journal against the live sources. A divergence (an event with no
source reality, source movement with no event) produces a
**correction event** — appended, never edited into history — and,
if material, a signal. It also:

- flags **proof-less closures** (an issue closed with no proof
  packet on its face) within one cycle — the anti-flattery
  mechanism: it fires on records, not on anyone's prose;
- verifies **aggregate and completion claims** against the live
  board before they are carried anywhere (§4.5's transit rule): a
  claim computed from a desk report while the board contradicts it
  is not carried, and the mismatch signal fires with the board's
  numbers;
- hunts **stale-face mismatches**: a wait whose discharging event
  has already occurred (its blocker closed) while the face still
  carries it as live;
- tracks the system's own health: signal latency, dead letters,
  adapter watermarks, journal lag;
- runs the **lost-waits census** as its standing measurement
  (``census.py``): the baseline on record (2026-12-16, before this
  system existed) is WhatDwellsBelow 12 of 27, DepthDriver 5 of
  206, GameRight 0 of 6. The target is a census that finds zero.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .census import run_census
from .conventions import WAIT_LABELS
from .envelope import make_event
from .finish import check_finish


@dataclass
class ReconcileReport:
    correction_events: list = field(default_factory=list)
    signals: list = field(default_factory=list)
    proofless_closures: list[tuple[str, int]] = field(default_factory=list)
    stale_faces: list[tuple[str, int, str]] = field(default_factory=list)
    divergences: list[str] = field(default_factory=list)


@dataclass
class ClaimVerdict:
    carried: bool
    board_numbers: dict = field(default_factory=dict)
    detail: str = ""


class Reconciler:
    def __init__(self, journal, github, repos: list[str]):
        self.journal = journal
        self.github = github
        self.repos = repos

    # ------------------------------------------------------------
    # Journal-vs-source replay
    # ------------------------------------------------------------

    def reconcile(self, now: float) -> ReconcileReport:
        report = ReconcileReport()
        read = self.journal.read()
        events = [event for _seq, event in read.events]
        # Divergence: journaled movement whose source reality is gone
        # or contradicted. GitHub wins; the journal gets a correction.
        for event in events:
            detail = self._check_event(event)
            if detail:
                report.divergences.append(detail)
                correction = make_event(
                    "journal.correction", occurred_at=now, observed_at=now, provenance="derived",
                    source_key=f"correction:{event.dedupe_key}:{now:.3f}",
                    source_record={"corrects": event.dedupe_key, "detail": detail},
                    ingress="reconciler", repo=event.repo, refs=dict(event.refs),
                    summary=f"Correction: {detail}",
                )
                self.journal.append(correction)
                report.correction_events.append(correction)
        # Proof-less closures and stale faces, read live per repo.
        for repo in self.repos:
            for issue in self.github.issues(repo):
                if issue.state == "closed":
                    verdict = check_finish(issue)
                    if not verdict.ok:
                        report.proofless_closures.append((repo, issue.number))
                if issue.state == "open" and "blocked" in issue.labels:
                    for ref in self._blocker_refs(issue):
                        blocker = self.github.issue(repo, ref)
                        if blocker is not None and blocker.state == "closed":
                            report.stale_faces.append(
                                (repo, issue.number, f"blocked by #{ref}, which is closed")
                            )
        return report

    def _check_event(self, event) -> str:
        if self.github is None or not event.repo:
            return ""
        if event.type == "pr.merged":
            pr = self.github.pr(event.repo, int(event.refs.get("pr", 0) or 0))
            if pr is not None and not pr.merged:
                return f"journal carries PR #{pr.number} merged; the board shows it unmerged"
        if event.type == "issue.closed":
            issue = self.github.issue(event.repo, int(event.refs.get("issue", 0) or 0))
            if issue is not None and issue.state != "closed":
                return f"journal carries issue #{issue.number} closed; the board shows it open"
        return ""

    @staticmethod
    def _blocker_refs(issue) -> list[int]:
        import re

        refs = []
        text = (issue.body or "") + "\n" + "\n".join(c.body for c in issue.comments)
        for match in re.finditer(r"(?i)blocked\s+by\s+#(\d+)", text):
            refs.append(int(match.group(1)))
        return refs

    # ------------------------------------------------------------
    # Aggregate claims: computed, never relayed (§4.5)
    # ------------------------------------------------------------

    def verify_open_count_claim(self, repo: str, claimed_open: int) -> ClaimVerdict:
        """A count claim is carried only if a fresh board read
        computes the same number; the read's numbers travel with
        the verdict either way."""
        issues = self.github.issues(repo)
        actual = sum(1 for i in issues if i.state == "open")
        numbers = {"repo": repo, "claimed_open": claimed_open, "board_open": actual}
        if actual == claimed_open:
            return ClaimVerdict(True, numbers, "the board read computes the claimed count")
        return ClaimVerdict(
            False, numbers,
            f"claim not carried: the board shows {actual} open issues in {repo}, not {claimed_open}",
        )

    def verify_completion_claim(self, repo: str, programme_open_labels: tuple[str, ...] = ()) -> ClaimVerdict:
        """A 'programme complete' claim is a board state: it is
        carried only when the board shows no open programme work."""
        open_issues = [i for i in self.github.issues(repo) if i.state == "open"]
        numbers = {"repo": repo, "board_open": len(open_issues),
                   "open_numbers": [i.number for i in open_issues]}
        if not open_issues:
            return ClaimVerdict(True, numbers, "the board shows the programme's board clear")
        return ClaimVerdict(
            False, numbers,
            f"claim not carried: {len(open_issues)} issues stand open in {repo} "
            f"({', '.join('#' + str(n) for n in numbers['open_numbers'])})",
        )

    # ------------------------------------------------------------
    # Health and the standing census
    # ------------------------------------------------------------

    def health(self, signals: list, now: float) -> dict:
        read = self.journal.read()
        latencies = [s.latency for s in signals if s.occurred_at]
        return {
            "journal_events": self.journal.count(),
            "journal_lag_seconds": (now - max((ev.observed_at for _s, ev in read.events), default=now)),
            "dead_letters": len(read.dead_letters),
            "signals": len(signals),
            "signal_latency_max": max(latencies) if latencies else 0.0,
            "signal_latency_mean": (sum(latencies) / len(latencies)) if latencies else 0.0,
            "chain": self.journal.verify().ok,
        }

    def census(self) -> dict:
        """The lost-waits census over the live boards — this
        system's standing measurement (§3.11)."""
        return run_census(self.github, self.repos)
