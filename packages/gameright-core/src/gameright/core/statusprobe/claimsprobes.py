"""The claims probes' execution (issue #963):
P1, the §3 grammar's release read on a
comment-form board, and P2, the domain claim
derivation on an assignment-form board. Each
probe's cleanup — the release, the finished
emission, the unassign — is attempted whatever
the standing reading was, so a probe never
leaves a claim of its own standing.
"""
from __future__ import annotations

from .. import statusclaim
from . import acts, judge, records
from .flight import Flight, _iso, _now, _poll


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


