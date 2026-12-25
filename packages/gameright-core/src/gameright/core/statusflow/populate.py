from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import statusmechanism, statuspacket, statusreport
from ..found import Found, _root
from .paths import FLOW_VERSION, PR_REPORT_KIND, STAGING_KIND, _refusal, _write_json, pr_report_path, staging_path


def build_populate(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    mode_override: str = "",
    read_override: str = "",
    dry_run: bool = False,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, staging) for one populate request — the
    staging dict is None when the request refused. The
    inputs are validated before the packet is generated,
    exactly as the report validates them, so a broken
    checkpoint never consumes a delta window; the roadmap
    memory is read before generation, because generation
    advances it and generate composes against the figures
    this window opened from."""
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            requester, "bad-config",
            "\n".join(problems + ["Nothing was written."]),
        )
    _marks, memory, problem = statuspacket.load_state(root)
    if problem:
        return _refusal(requester, "bad-state", problem)
    watch = statuspacket.resolve_watch(
        config, requester, repos_override, mode_override, read_override
    )
    if not watch.checkpoint:
        return _refusal(
            requester, "no-checkpoint",
            "no checkpoint is configured for this watch: "
            "populate lifts Active Work from the driver "
            "checkpoint's machine-lifted block, and no path "
            "is named. Declare checkpoint: in "
            "design/status.yaml (the requester's profile, or "
            "the top level). Nothing was written.",
        )
    checkpoint_path = statusreport._resolve(root, watch.checkpoint)
    if not checkpoint_path.is_file():
        return _refusal(
            requester, "checkpoint-missing",
            f"the configured checkpoint {checkpoint_path} is "
            "not a file. Nothing was written.",
        )
    try:
        checkpoint_text = checkpoint_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return _refusal(
            requester, "checkpoint-missing",
            f"the configured checkpoint {checkpoint_path} "
            "cannot be read as UTF-8 text. Nothing was written.",
        )
    entries, problem = statusreport.parse_active_work(checkpoint_text)
    if problem:
        return _refusal(
            requester, "bad-checkpoint",
            problem.rstrip(".") + ". Nothing was written.",
        )
    steps = statusmechanism.parse_next_steps(checkpoint_text)
    prior = {
        repo: dict(figures)
        for repo, figures in memory.get(watch.requester, {}).items()
    }
    found, packet = statuspacket.build_packet(
        root,
        requester=requester,
        repos_override=repos_override,
        mode_override=mode_override,
        read_override=read_override,
        dry_run=dry_run,
        now=now,
        active_work=entries,
        next_steps=steps,
        claims_ledger=True,
        gauges=True,
    )
    if packet is None or found.status == "FAIL":
        return found, None
    finishes = [
        section["window"]["until"]
        for section in packet["repos"]
        if section.get("read") == "ok" and section.get("window")
    ]
    staging = {
        "kind": STAGING_KIND,
        "version": FLOW_VERSION,
        "requester": watch.requester,
        "generated_at": packet["generated_at"],
        "read_finished_at": max(finishes) if finishes else packet["generated_at"],
        "packet": packet,
        "active_work": [[name, work] for name, work in entries],
        "prior_roadmaps": prior,
    }
    lines = list(found.lines)
    fields = dict(found.fields)
    fields["requester"] = watch.requester
    if dry_run:
        lines.append(
            "dry run: populate built the staging in memory "
            "only — no flow files written, no watermark moved."
        )
        fields["staging"] = ""
        fields["pr_reports"] = 0
        return Found(lines=lines, status=found.status, fields=fields), staging
    pr_files: list[str] = []
    for section in packet["repos"]:
        repo = section["repo"]
        path = pr_report_path(root, watch.requester, repo)
        if section.get("read") == "ok":
            record = {
                "kind": PR_REPORT_KIND,
                "version": FLOW_VERSION,
                "repo": repo,
                "requester": watch.requester,
                "read": "ok",
                "window": section.get("window") or {},
                "merged": section["prs"]["merged"],
                "merged_count": section["prs"]["merged_count"],
            }
        else:
            record = {
                "kind": PR_REPORT_KIND,
                "version": FLOW_VERSION,
                "repo": repo,
                "requester": watch.requester,
                "read": section.get("read", "failed"),
                "problem": section.get("problem", ""),
                "merged": [],
                "merged_count": 0,
            }
        problem = _write_json(path, record)
        if problem:
            lines.append(problem + "; the packet stands, and its watermarks stand as the packet left them.")
            fields["staging"] = ""
            return Found(lines=lines, status="FAIL", fields=fields), None
        pr_files.append(str(path))
    stage_file = staging_path(root, watch.requester)
    staging["pr_reports"] = pr_files
    problem = _write_json(stage_file, staging)
    if problem:
        lines.append(problem + "; the packet stands, and its watermarks stand as the packet left them.")
        fields["staging"] = ""
        return Found(lines=lines, status="FAIL", fields=fields), None
    lines.append(
        f"populate: staging written to {stage_file}; "
        f"{len(pr_files)} PR report file(s) beside it, one "
        "per tracked repo; the window is fixed — generate "
        "composes against it without moving any watermark."
    )
    fields["staging"] = str(stage_file)
    fields["pr_reports"] = len(pr_files)
    return Found(lines=lines, status=found.status, fields=fields), staging


def populate(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status populate``."""
    found, _staging = build_populate(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
        mode_override=str(getattr(ctx.args, "mode", "") or ""),
        read_override=str(getattr(ctx.args, "read", "") or ""),
        dry_run=bool(getattr(ctx.args, "dry_run", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
