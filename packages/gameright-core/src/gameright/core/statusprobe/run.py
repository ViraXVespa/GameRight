"""The probe command (issue #963): ``probe
ledger`` writes the set's five-part records to a
ledger file before any injection exists; ``probe
run`` executes a named subset against a scratch
watch root, appending each probe's acts and
readings to the ledger and printing the divergence
ledger as its exit. The run's Found status is PASS
when the run itself completed — the suite's exit
is the divergence ledger, never a pass claim; a
probe whose own machinery malfunctioned is
invalid, files nothing, and re-runs.
"""
from __future__ import annotations

import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from ..found import Found, _root
from . import claimsprobes, execute, records
from .flight import Flight


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _cli() -> str:
    return (
        os.environ.get("GAMERIGHT_CLI")
        or shutil.which("gameright")
        or sys.argv[0]
    )


_RUNNERS = {
    "P1": claimsprobes.run_p1,
    "P2": claimsprobes.run_p2,
    "P3": execute.run_p3,
    "P4": execute.run_p4,
}


def run_probes(
    root: Path,
    ledger_path: Path,
    *,
    requester: str = "probe963",
    deployment: Path | None = None,
    wanted: list[str] | None = None,
    pr_number: int = 0,
    agent: str = "probe-963",
    worker: str = "gr-963-probe",
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    moment = now if now is not None else datetime.now(timezone.utc)
    ledger, problem = records.load_ledger(ledger_path)
    if ledger is None:
        return Found(
            lines=[problem, "The run did not start."],
            status="FAIL",
            fields={"error": "bad-ledger"},
        ), None
    # The records stand in the ledger before any
    # injection exists — the settled form's first act.
    problem = records.save_ledger(ledger_path, ledger)
    if problem:
        return Found(
            lines=[problem, "The run did not start."],
            status="FAIL",
            fields={"error": "bad-ledger"},
        ), None
    chosen = [
        probe
        for probe in records.PROBES
        if probe["runnable"]
        and (not wanted or probe["id"] in wanted)
        and (probe["id"] != "P5" or pr_number)
    ]
    flight = Flight(
        root, requester,
        deployment or Path("."), agent, worker,
    )
    run_record: dict = {
        "started_at": _iso(moment),
        "requester": requester,
        "probes": {},
    }
    ledger["runs"].append(run_record)
    lines: list[str] = []
    divergences: list[dict] = []
    invalid: list[str] = []
    passed: list[str] = []
    if flight.problem:
        for probe in chosen:
            run_record["probes"][probe["id"]] = {
                "state": "invalid", "problem": flight.problem,
            }
            invalid.append(probe["id"])
    else:
        needs_packet = any(
            probe["id"] in ("P1", "P2", "P3", "P4") for probe in chosen
        )
        if needs_packet:
            packet = flight.packet()
            for repo in (records.DD_REPO, records.GR_REPO):
                section = flight.section(packet, repo)
                issues = (section or {}).get("issues") or {}
                flight.baselines[repo] = int(
                    issues.get("remaining_open") or 0
                )
            run_record["baselines"] = dict(flight.baselines)
            # The probe issues are P3's injection and
            # P1/P2's vehicles — created before any
            # claim act, their numbers recorded from
            # the creation acts themselves.
            for probe_id, repo in (
                ("P1", records.DD_REPO), ("P2", records.GR_REPO),
            ):
                if any(p["id"] in (probe_id, "P3") for p in chosen):
                    _number, problem = flight.create_issue(probe_id, repo)
                    if problem:
                        run_record.setdefault("problems", []).append(problem)
            run_record["issues"] = dict(flight.issues)
            records.save_ledger(ledger_path, ledger)
        for probe in chosen:
            record: dict = {}
            if probe["id"] == "P5":
                state, divergence = execute.run_p5(
                    flight, probe, record, pr_number, _cli(),
                    ledger_path.parent,
                )
            else:
                state, divergence = _RUNNERS[probe["id"]](
                    flight, probe, record
                )
            record["state"] = state
            run_record["probes"][probe["id"]] = record
            if divergence:
                divergences.append(divergence)
                ledger["divergences"].append(divergence)
            if state == "pass":
                passed.append(probe["id"])
            elif state == "invalid":
                invalid.append(probe["id"])
            lines.append(
                f"{probe['id']} ({probe['hop']}): {state}"
            )
            records.save_ledger(ledger_path, ledger)
        # Cleanup runs whatever the verdicts were.
        for probe_id, repo in (
            ("P1", records.DD_REPO), ("P2", records.GR_REPO),
        ):
            if flight.issues.get(repo):
                problem = flight.close_issue(repo, probe_id)
                if problem:
                    run_record.setdefault("problems", []).append(problem)
    run_record["finished_at"] = _iso(
        datetime.now(timezone.utc)
    )
    records.save_ledger(ledger_path, ledger)
    for divergence in divergences:
        lines.append(
            "divergence "
            f"{divergence['probe']} at {divergence['hop']} "
            f"({divergence['surface']}): injected "
            f"{divergence['injected']} — read "
            f"{divergence['actual']}"
        )
    lines.append(
        f"the divergence ledger stands at {ledger_path}: "
        f"{len(divergences)} divergence(s) this run, "
        f"{len(passed)} probe(s) passed, "
        f"{len(invalid)} invalid"
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "requester": requester,
            "ledger": str(ledger_path),
            "divergences": len(divergences),
            "invalid": len(invalid),
            "passed": len(passed),
        },
    ), run_record


def probe(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status probe``."""
    args = ctx.args
    ledger_raw = str(getattr(args, "ledger", "") or "")
    if not ledger_raw:
        found = Found(
            lines=[
                "no ledger is named: pass --ledger PATH — the "
                "probe records stand in the ledger before any "
                "injection exists, and the run appends to it."
            ],
            status="FAIL",
            fields={"error": "no-ledger"},
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    ledger_path = Path(ledger_raw).expanduser()
    if not bool(getattr(args, "run", False)):
        ledger, problem = records.load_ledger(ledger_path)
        if ledger is None:
            ctx.out.extend([problem, "No ledger was written."])
            return "FAIL", {"error": "bad-ledger"}
        problem = records.save_ledger(ledger_path, ledger)
        if problem:
            ctx.out.extend([problem, "No ledger was written."])
            return "FAIL", {"error": "bad-ledger"}
        lines = [
            f"the probe ledger stands at {ledger_path}: "
            f"{len(ledger['probes'])} probe record(s), "
            f"{sum(1 for p in ledger['probes'] if p['runnable'])} "
            "runnable, written before any injection exists"
        ]
        for probe in ledger["probes"]:
            lines.append(
                f"{probe['id']} ({probe['hop']}): {probe['surface']}"
                + ("" if probe["runnable"] else " — remainder, not run")
            )
        ctx.out.extend(lines)
        return "PASS", {
            "ledger": str(ledger_path),
            "probes": len(ledger["probes"]),
        }
    root = _root(ctx)
    deployment_raw = str(getattr(args, "deployment", "") or "")
    deployment = (
        Path(deployment_raw).expanduser()
        if deployment_raw
        else Path(
            os.environ.get("GAMERIGHT_SIGNAL_DEPLOYMENT", ".")
        )
    )
    wanted = [
        str(item).strip()
        for item in (getattr(args, "probe", None) or [])
        if str(item).strip()
    ]
    found, _record = run_probes(
        root,
        ledger_path,
        requester=str(
            getattr(args, "requester", "") or "probe963"
        ),
        deployment=deployment,
        wanted=wanted or None,
        pr_number=int(getattr(args, "pr", 0) or 0),
        agent=str(getattr(args, "agent", "") or "probe-963"),
        worker=str(getattr(args, "worker", "") or "gr-963-probe"),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
