"""One probe run's shared state (issue #963):
the scratch watch the probes judge against, the
probe issues the run created, the baselines its
probes judge from, and the reads every probe
shares — the packet, the claims section, the
domain claims read, and the layer's own records
for the ingestion leg. A read-back is polled
inside its settle window: the window is a
deadline, not a delay — the first reading at
which the injected truth stands is the reading
of record, and a truth that never stands inside
the window is judged on the final reading.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path

from .. import statusclaims, statuspacket
from ..statuspacket import dbrecords
from . import acts, records


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _poll(window: int, read):
    """Read now, then every 20 seconds until the
    window closes; returns (reading, problem) from
    the last read. ``read`` returns (value, problem,
    satisfied) — polling stops early when satisfied."""
    deadline = time.monotonic() + max(window, 0)
    value, problem = None, ""
    while True:
        value, problem, satisfied = read()
        if satisfied or problem or time.monotonic() >= deadline:
            return value, problem
        time.sleep(min(20.0, max(deadline - time.monotonic(), 0)))


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Flight:
    """One run's shared state: the scratch watch,
    the probe issues it created, and the baselines
    its probes judge against."""

    def __init__(
        self, root: Path, requester: str, deployment: Path,
        agent: str, worker: str,
    ):
        self.root = root
        self.requester = requester
        self.deployment = deployment
        self.agent = agent
        self.worker = worker
        self.problem = ""
        config, problems = statuspacket.load_config(root)
        if problems:
            self.problem = "; ".join(problems)
            self.watch = None
            self.domain_cfg = None
            return
        self.watch = statuspacket.resolve_watch(config, requester, None, "", "")
        self.domain_cfg = getattr(self.watch, "claims_domain", None)
        self.baselines: dict[str, int] = {}
        self.issues: dict[str, int] = {}
        self.first_sections: dict[str, dict] = {}

    # -- shared reads -------------------------------------------------

    def packet(self) -> dict | None:
        _found, packet = statuspacket.build_packet(
            self.root, requester=self.requester, claims_ledger=True
        )
        if packet and self.issues:
            # The earliest post-creation sections are
            # P3's deciding read: a later packet's
            # window has already consumed the probe
            # issues' creation, so their standing in
            # a section's new-issues list is read
            # from the first packet that could carry
            # it, never from a later one.
            for repo in self.issues:
                if repo not in self.first_sections:
                    section = self.section(packet, repo)
                    if section is not None:
                        self.first_sections[repo] = section
        return packet

    def section(self, packet: dict | None, repo: str) -> dict | None:
        if not packet:
            return None
        for section in packet.get("repos") or []:
            if section.get("repo") == repo:
                return section
        return None

    def claims_section(self, repo: str) -> dict | None:
        _found, section = statusclaims.run_claims_check(
            self.root, requester=self.requester, repos_override=[repo]
        )
        return section

    def domain_claims(self):
        from .. import statusclaimdomain

        if not statusclaimdomain.configured(self.domain_cfg):
            return None, None, "no domain claims leg is declared"
        try:
            read = statusclaimdomain.open_read(self.domain_cfg)
            if read is None:
                return None, None, "the domain claims read did not open"
            claims, span = read.standing_claims()
        except statusclaimdomain.ReadProblem as exc:
            return None, None, str(exc)
        return claims, span, ""

    def layer_records(self, repo: str) -> dict | None:
        try:
            return dbrecords._load_db_records(self.watch, repo)
        except Exception:
            return None

    # -- probe issues ---------------------------------------------------

    def create_issue(self, probe_id: str, repo: str) -> tuple[int, str]:
        token = f"[probe-963 {probe_id}]"
        body = (
            f"{token} This issue is a probe item for the "
            "reporting-chain probe suite (GameRight #963): a "
            "known-answer injection at a chain source, created "
            "by the probe run and closed by its cleanup. It "
            "carries no work and asks for none."
        )
        if repo == records.DD_REPO:
            # The claim act claims under the Row the issue's
            # derivation record settles, and an exception
            # record settles no Row — so the probe item's
            # body carries a predicted Row in the grammar's
            # own form: DepthDriver's Repo tooling row, the
            # terrain a claim on the house's tooling
            # exercises, named here so the record is the
            # source a reader can check.
            body += "\n\nRow (predicted): repo-tooling"
        number, problem = acts.gh_issue_create(
            repo,
            f"{token} reporting-chain probe item — bounded, self-cleaning",
            body,
        )
        if not problem:
            self.issues[repo] = number
        return number, problem

    def close_issue(self, repo: str, probe_id: str) -> str:
        number = self.issues.get(repo) or 0
        if not number:
            return ""
        return acts.gh_issue_close(
            repo, number,
            f"Probe cleanup (GameRight #963, {probe_id}): the "
            "probe's readings stand in its ledger; this item "
            "carried no work.",
        )


