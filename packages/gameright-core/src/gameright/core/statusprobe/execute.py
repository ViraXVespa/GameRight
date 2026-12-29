"""The probes' execution (issue #963): each
probe's injection and read-backs, run against a
scratch watch root so no live requester's packet,
watermarks, or report ever moves under a probe.
A seam's failure marks its probe invalid; a
reading that disagrees after its window is a
divergence. Cleanup acts run whatever the verdict
was — a probe that leaves a standing false record
has failed as a probe.
"""
from __future__ import annotations

from pathlib import Path

from . import acts, judge, records
from .flight import Flight, _iso, _now, _poll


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

