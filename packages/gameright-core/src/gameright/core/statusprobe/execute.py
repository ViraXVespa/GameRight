"""The probes' execution (issue #963): each
probe's injection and read-backs, run against a
scratch watch root so no live requester's packet,
watermarks, or report ever moves under a probe.
A read-back is polled inside its settle window —
the window is a deadline, not a delay: the first
reading at which the injected truth stands is
recorded with its instant, and a truth that never
stands inside the window is judged on the final
reading. A seam's failure marks its probe invalid;
a reading that disagrees after its window is a
divergence. Cleanup acts run whatever the verdict
was — a probe that leaves a standing false record
has failed as a probe.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path

from .. import statusclaim, statusclaims, statuspacket
from ..statuspacket import dbrecords
from . import acts, judge, records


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


def run_p1(flight: Flight, probe: dict, record: dict) -> tuple[str, dict | None]:
    repo = records.DD_REPO
    issue = flight.issues.get(repo) or 0
    if not issue:
        return "invalid", None
    found = statusclaim.run_claim(
        flight.root, requester=flight.requester, repo=repo,
        issue=issue, agent=flight.agent, batch="probe-963",
    )
    record["claim_act"] = found.status
    if found.status == "FAIL":
        record["problem"] = " ".join(found.lines)
        return "invalid", None
    state, divergence = "invalid", None
    try:
        def read_live():
            section = flight.claims_section(repo)
            read_state, _div = judge.judge_claim_live(
                probe, section, repo, issue, flight.agent, _iso(_now())
            )
            return section, "", read_state == "pass"

        section, problem = _poll(120, read_live)
        if problem:
            record["problem"] = problem
        else:
            state, divergence = judge.judge_claim_live(
                probe, section, repo, issue, flight.agent, _iso(_now())
            )
            if state == "pass":
                record["live_read"] = state
    finally:
        # The release is the probe's cleanup as well as its
        # second injection: it is attempted whatever the
        # live reading was, and its read-back is judged
        # when the live side stood.
        found = statusclaim.run_claim(
            flight.root, requester=flight.requester, repo=repo,
            issue=issue, agent=flight.agent, release=True,
        )
        record["release_act"] = found.status
        if found.status == "FAIL":
            record.setdefault("cleanup_problems", []).append(
                " ".join(found.lines)
            )
    if record.get("live_read") == "pass" and record["release_act"] != "FAIL":
        def read_released():
            section = flight.claims_section(repo)
            read_state, _div = judge.judge_claim_released(
                probe, section, repo, issue, flight.agent, _iso(_now())
            )
            return section, "", read_state == "pass"

        section, problem = _poll(120, read_released)
        if problem:
            return "invalid", None
        state, divergence = judge.judge_claim_released(
            probe, section, repo, issue, flight.agent, _iso(_now())
        )
        if state == "pass":
            packet = flight.packet()
            state, divergence = judge.judge_claim_released(
                probe, (packet or {}).get("claims"), repo, issue,
                flight.agent, _iso(_now()),
            )
            record["packet_claims_read"] = state
    return state, divergence


def run_p2(flight: Flight, probe: dict, record: dict) -> tuple[str, dict | None]:
    repo = records.GR_REPO
    issue = flight.issues.get(repo) or 0
    if not issue:
        return "invalid", None
    problem = acts.gh_issue_assign(repo, issue, "ViraXVespa", True)
    record["assign"] = problem or "ok"
    ref = f"GameRight#{issue}"
    problem = acts.emit(
        flight.deployment, "started", flight.worker, ref,
        "probe-963 P2: the derivation claim probe",
    )
    record["started_emission"] = problem or "ok"
    if problem:
        record["problem"] = problem
        return "invalid", None
    state, divergence = "invalid", None
    try:
        def read_domain():
            claims, span, read_problem = flight.domain_claims()
            if read_problem:
                record["domain_read_problem"] = read_problem
            read_state, _div = judge.judge_domain_claims(
                probe, claims, span, repo, issue, flight.worker,
                True, _iso(_now()),
            )
            return (claims, span), "", read_state == "pass"

        (claims, span), problem = _poll(180, read_domain)
        if not problem:
            state, divergence = judge.judge_domain_claims(
                probe, claims, span, repo, issue, flight.worker,
                True, _iso(_now()),
            )
            if state == "pass":
                packet = flight.packet()
                state, divergence = judge.judge_claim_live(
                    probe, (packet or {}).get("claims"), repo, issue,
                    flight.worker, _iso(_now()),
                )
                record["packet_claims_read"] = state
    finally:
        # The finished emission is the probe's cleanup as
        # well as its second injection: it fires whatever
        # the standing reading was, so the probe never
        # leaves a standing claim of its own standing.
        problem = acts.emit(
            flight.deployment, "finished", flight.worker, ref,
            "probe-963 P2: the derivation claim released",
        )
        record["finished_emission"] = problem or "ok"
        if problem:
            record.setdefault("cleanup_problems", []).append(problem)
        problem = acts.gh_issue_assign(repo, issue, "ViraXVespa", False)
        record["unassign"] = problem or "ok"
    if state == "pass" and record["finished_emission"] == "ok":
        def read_domain_gone():
            claims, span, _p = flight.domain_claims()
            read_state, _div = judge.judge_domain_claims(
                probe, claims, span, repo, issue, flight.worker,
                False, _iso(_now()),
            )
            return (claims, span), "", read_state == "pass"

        (claims, span), problem = _poll(180, read_domain_gone)
        if problem:
            return "invalid", None
        state, divergence = judge.judge_domain_claims(
            probe, claims, span, repo, issue, flight.worker,
            False, _iso(_now()),
        )
        if state == "pass":
            packet = flight.packet()
            state, divergence = judge.judge_claim_released(
                probe, (packet or {}).get("claims"), repo, issue,
                flight.worker, _iso(_now()),
            )
            record["packet_claims_reread"] = state
    return state, divergence


def run_p3(flight: Flight, probe: dict, record: dict) -> tuple[str, dict | None]:
    targets = [
        (records.DD_REPO, flight.issues.get(records.DD_REPO) or 0),
        (records.GR_REPO, flight.issues.get(records.GR_REPO) or 0),
    ]
    if any(not number for _repo, number in targets):
        return "invalid", None

    def layer_carries(repo: str, issue: int) -> bool:
        loaded = flight.layer_records(repo)
        rows = (loaded or {}).get("issues") or []
        return any(int(row.get("number") or 0) == issue for row in rows)

    def read_sections():
        packet = flight.packet()
        done = packet is not None and all(
            layer_carries(repo, issue) for repo, issue in targets
        )
        return packet, "", done

    packet, problem = _poll(600, read_sections)
    if problem or packet is None:
        return "invalid", None
    for repo, issue in targets:
        baseline = flight.baselines.get(repo, 0)
        record[f"layer_carries_{repo}"] = layer_carries(repo, issue)
        section = flight.section(packet, repo)
        _state, _div, remaining = judge.judge_packet_issue(
            probe, section, repo, issue, baseline, _iso(_now())
        )
        record[f"remaining_{repo}"] = remaining
        record[f"delta_{repo}"] = remaining - baseline
        first = flight.first_sections.get(repo) or {}
        first_numbers = [
            int(item.get("number") or 0)
            for item in (first.get("issues") or {}).get("new") or []
        ]
        record[f"first_new_{repo}"] = first_numbers
        if not record[f"layer_carries_{repo}"]:
            return "divergence", judge._divergence(
                probe, "the layer's ingestion (the boards' records)",
                f"{repo}#{issue} standing in the layer's "
                "records inside the ingestion window",
                "the layer's records do not carry the issue "
                "at the window's end",
                _iso(_now()),
            )
        if issue in first_numbers or remaining - baseline >= 1:
            continue
        return "divergence", judge._divergence(
            probe, "the status packet's repo section (db form)",
            f"{repo}#{issue} counted in the section — in "
            "its new-issues list or in remaining_open "
            f"risen from the baseline {baseline}",
            f"the layer carries the issue and the "
            f"section's remaining_open reads {remaining} "
            f"with new list {first_numbers!r}",
            _iso(_now()),
        )
    return "pass", None


def run_p4(flight: Flight, probe: dict, record: dict) -> tuple[str, dict | None]:
    from .. import statusflow
    from ..statusreport.doors import _display

    found, staging = statusflow.build_populate(
        flight.root, requester=flight.requester
    )
    if staging is None or found.status == "FAIL":
        record["populate"] = found.status
        record["problem"] = " ".join(found.lines)
        return "invalid", None
    packet = staging["packet"]
    found, text = statusflow.build_generate(
        flight.root, requester=flight.requester
    )
    if text is None or found.status == "FAIL":
        record["generate"] = found.status
        record["problem"] = " ".join(found.lines)
        return "invalid", None
    display = {
        section["repo"]: _display(section["repo"])
        for section in packet.get("repos") or []
    }
    return judge.judge_report(probe, packet, text, display, _iso(_now()))


def run_p5(
    flight: Flight, probe: dict, record: dict, pr_number: int, cli: str,
    scratch: Path,
) -> tuple[str, dict | None]:
    if not pr_number:
        return "invalid", None
    repo = records.GR_REPO
    pr_read, problem = acts.gh_pr_read(repo, pr_number)
    if problem:
        return "invalid", None
    sha = (pr_read or {}).get("head", {}).get("sha") or ""
    checks, problem = acts.gh_check_runs(repo, sha)
    if problem or not checks:
        return "invalid", None
    runs_path = scratch / "p5-check-runs.json"
    pr_path = scratch / "p5-pr-read.json"
    runs_path.write_text(json_text(checks), encoding="utf-8")
    pr_path.write_text(json_text(pr_read), encoding="utf-8")
    file_fields, problem = acts.pr_verify_fields(
        [
            cli, "status", "pr-verify",
            "--check-runs", str(runs_path), "--pr-read", str(pr_path),
        ]
    )
    if problem:
        record["file_form"] = problem
        return "invalid", None
    serve_url = ""
    if isinstance(flight.domain_cfg, dict):
        serve_url = str(flight.domain_cfg.get("url") or "")
    serve_fields, problem = acts.pr_verify_fields(
        [
            cli, "status", "pr-verify", "--serve", serve_url,
            "--repo", repo, "--pr", str(pr_number),
        ]
    )
    if problem:
        record["serve_form"] = problem
        return "invalid", None
    record["file_state"] = file_fields.get("state", "")
    record["serve_state"] = serve_fields.get("state", "")
    return judge.judge_verify(probe, serve_fields, file_fields, _iso(_now()))


def json_text(data) -> str:
    import json

    return json.dumps(data, indent=2) + "\n"


def _now() -> datetime:
    return datetime.now(timezone.utc)
