"""The Status Update flow (issue #961): the Author's two
requests, ``gameright status populate`` and ``gameright
status generate``.

Her flow, as she specified it (2026-12-17): a Status Update
request arrives; the caller sends a ``populate`` request to
the tool; the tool generates a staging file — everything
except the notable points — and a PR report file per tracked
repo; the caller reads the PR reports, writes the notable
work into a separate file (machine-readable, per-repo
separated); the caller sends the ``generate`` request; the
tool composes the report from the staging file and the
notables file and writes it as a file; the caller edits the
generated file and returns its contents verbatim.

``status report`` is the neighbouring form this replaces
for her flow: it regenerates the packet inside its own run
(so the delta window is consumed at composition time, not
fixed at request time) and delivers the report as stdout.
The packet machinery is populate's engine, adopted whole —
the packet build, its per-requester watermarks, its
cross-checks — reshaped to the flow's file forms, not
replaced.

The denominated forms:

- **Populate fixes the window.** Populate performs the
  reading (the packet build, with the report's cross-checks
  riding, from inputs validated before generation exactly
  as ``status report`` validates them, so a broken input
  never consumes a window). The watermarks advance at
  populate, to each repo's own read finish (the stamp rule,
  issue #961); generate never touches the state file, so a
  report can be regenerated against the same window without
  consuming the next one.
- **The files** stand under ``status-flow/`` in the
  watching tree: ``staging-<requester>.json`` (the packet,
  the checkpoint's Active Work entries, and the roadmap
  memory as it stood before populate — everything generate
  composes from), one ``prs-<requester>-<Repo>.json`` per
  tracked repo (its window and its merged PRs; a repo whose
  read failed carries its problem there, never a fabricated
  empty list), and ``report-<requester>.md`` (generate's
  output, the file the caller edits and returns verbatim).
- **The notables file** is JSON: ``{"repos": {"owner/name":
  ["<bullet>", ...]}}`` — per-repo separated, machine
  readable. A repo the staging file does not carry, or a
  bullet that is not a non-empty string, refuses in plain
  words before anything is written.
- **The composition rule** (the finding on #961's face):
  the composed report carries live state — the clocks, the
  Active Work, the Completed Work counts, the live check
  findings — and standing history as counts, its
  enumeration left in the detailed output that owns it
  (the claims ledger renders composed here: collisions
  named, lapsed/released/malformed counted, the full lines
  in `gameright status claims-check`).

MCP classification (see ``gameright.core.mcp.ACCESS``):
both requests are **writes** — populate writes its files
and moves the watermarks; generate writes the report file.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from . import statusmechanism, statuspacket, statusreport
from .found import Found, _root

FLOW_DIR_REL = "status-flow"
STAGING_KIND = "gameright-status-staging"
PR_REPORT_KIND = "gameright-status-pr-report"
FLOW_VERSION = 1
_SLUG_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _slug(name: str) -> str:
    """A requester or repo name as a file-name part: the
    name itself where it is already file-safe, its unsafe
    characters folded to dashes where it is not."""
    return _SLUG_RE.sub("-", name).strip("-") or "default"


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def staging_path(root: Path, requester: str) -> Path:
    return root / FLOW_DIR_REL / f"staging-{_slug(requester)}.json"


def pr_report_path(root: Path, requester: str, repo: str) -> Path:
    return (
        root / FLOW_DIR_REL
        / f"prs-{_slug(requester)}-{_slug(_display(repo))}.json"
    )


def report_path(root: Path, requester: str) -> Path:
    return root / FLOW_DIR_REL / f"report-{_slug(requester)}.md"


def _write_json(path: Path, data: dict) -> str:
    """Write one JSON file; "" on success, else the problem
    in plain words."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        return f"the file could not be written to {path} ({exc.strerror or exc})"
    return ""


def _refusal(requester: str, error: str, line: str) -> tuple[Found, None]:
    return Found(
        lines=[line], status="FAIL",
        fields={"requester": requester, "error": error},
    ), None


# ---------------------------------------------------------------------------
# populate — the reading, fixed into files.
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# generate — the composition, from the fixed window.
# ---------------------------------------------------------------------------


def _parse_notables(
    text: str, known: set[str]
) -> tuple[dict[str, list[str]], str]:
    """(bullets by display name, problem) for the caller's
    notables file: JSON, ``{"repos": {"owner/name":
    [bullet, ...]}}``. A repo the staging does not carry, a
    section that is not a list, or a bullet that is not a
    non-empty string is a problem in plain words — the file
    is the report's one hand-written input, so a typo in it
    is named, never silently dropped."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return {}, f"the notables file is not JSON ({exc})"
    if not isinstance(data, dict) or not isinstance(data.get("repos"), dict):
        return {}, (
            'the notables file is not the denominated shape '
            '({"repos": {"owner/name": ["<bullet>", ...]}})'
        )
    bullets: dict[str, list[str]] = {}
    for repo, items in data["repos"].items():
        if repo not in known:
            return {}, (
                f"the notables file names {repo!r}, which is "
                f"not one of the staging file's repos "
                f"({', '.join(sorted(known))})"
            )
        if not isinstance(items, list) or any(
            not isinstance(item, str) or not item.strip() for item in items
        ):
            return {}, (
                f"the notables file's {repo} section is not "
                "a list of non-empty bullet strings"
            )
        bullets[_display(repo)] = [item.strip() for item in items]
    return bullets, ""


def build_generate(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    notables: str = "",
    out: str = "",
    now: datetime | None = None,
) -> tuple[Found, str | None]:
    """(Found, report text) for one generate request — the
    text is None when the request refused. Generate reads
    the staging file populate fixed and the caller's
    notables file, composes by the composition rule, and
    writes the report file. It never opens the watermark
    state: regenerating a report consumes nothing."""
    stage_file = staging_path(root, requester)
    if not stage_file.is_file():
        return _refusal(
            requester, "no-staging",
            f"no staging file stands at {stage_file}: "
            "generate composes from the window a populate "
            "request fixed. Run `gameright status populate` "
            "first. Nothing was written.",
        )
    try:
        staging = json.loads(stage_file.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return _refusal(
            requester, "bad-staging",
            f"the staging file {stage_file} cannot be read "
            "as the staging JSON. Run populate again to fix "
            "a fresh window. Nothing was written.",
        )
    if (
        not isinstance(staging, dict)
        or staging.get("kind") != STAGING_KIND
        or staging.get("version") != FLOW_VERSION
        or not isinstance(staging.get("packet"), dict)
    ):
        return _refusal(
            requester, "bad-staging",
            f"the staging file {stage_file} is not a "
            f"{STAGING_KIND} (version {FLOW_VERSION}) "
            "record. Run populate again to fix a fresh "
            "window. Nothing was written.",
        )
    if staging.get("requester") != requester:
        return _refusal(
            requester, "bad-staging",
            f"the staging file {stage_file} was populated "
            f"for requester {staging.get('requester')!r}, "
            f"not {requester!r}. Run populate for this "
            "requester. Nothing was written.",
        )
    packet = staging["packet"]
    known = {section["repo"] for section in packet["repos"]}
    bullets: dict[str, list[str]] = {}
    if notables:
        notables_path = statusreport._resolve(root, notables)
        if not notables_path.is_file():
            return _refusal(
                requester, "notables-missing",
                f"the notables file {notables_path} is not "
                "a file. Nothing was written.",
            )
        try:
            notables_text = notables_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return _refusal(
                requester, "bad-notables",
                f"the notables file {notables_path} cannot "
                "be read as UTF-8 text. Nothing was written.",
            )
        bullets, problem = _parse_notables(notables_text, known)
        if problem:
            return _refusal(
                requester, "bad-notables",
                problem.rstrip(".") + ". Nothing was written.",
            )
    entries = [
        (str(name), str(work))
        for name, work in staging.get("active_work") or []
    ]
    prior = staging.get("prior_roadmaps") or {}
    lines, problem = statusreport._render(
        packet, entries, bullets, prior, compose=True
    )
    if problem:
        return _refusal(requester, "unsourced-field", problem)
    text = "\n".join(lines) + "\n"
    out_path = (
        statusreport._resolve(root, out) if out else report_path(root, requester)
    )
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
    except OSError as exc:
        return _refusal(
            requester, "write-failed",
            f"the report could not be written to {out_path} "
            f"({exc.strerror or exc}).",
        )
    notable_count = sum(len(items) for items in bullets.values())
    found = Found(
        lines=[
            f"status report for requester {requester!r} "
            f"composed from {stage_file} (window fixed at "
            f"populate, read finished "
            f"{staging.get('read_finished_at', '')}) and "
            f"written to {out_path}; {notable_count} notable "
            "bullet(s) carried. Edit the file and return "
            "its contents verbatim; no watermark moved."
        ],
        status="PASS",
        fields={
            "requester": requester,
            "repos": len(packet["repos"]),
            "notables": notable_count,
            "staging": str(stage_file),
            "report": str(out_path),
        },
    )
    return found, text


def generate(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status generate``."""
    found, _text = build_generate(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        notables=str(getattr(ctx.args, "notables", "") or ""),
        out=str(getattr(ctx.args, "out", "") or ""),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
