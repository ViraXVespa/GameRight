from __future__ import annotations
from pathlib import Path
from .. import statuspacket
from ..found import Found, _root
from .packet import _attribute, _display, _packet_candidate, _resolve
from .lines import brief_lines
from .parse import parse_completed_work, parse_receipts


def build_brief(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
) -> tuple[Found, dict | None]:
    """Assemble one brief over the resolved watch. Returns
    (Found, brief) — the brief dict is None when the run
    refused before gathering (bad config, unreadable state,
    empty pool), mirroring the packet's own refusals.

    The brief: ``requester``, the ``packet`` read (path and
    generation instant, or the gap that stood instead), the
    ``sources`` header facts, one ``repos`` entry per watched
    repo (its window, its items — each ``{text, source}`` —
    and its notes), the ``other`` items no source tied to a
    watched repo, and the ``gaps``: every declared source
    that could not be read, named with its problem."""
    config, problems = statuspacket.load_config(root)
    if problems:
        return Found(
            lines=problems + ["Nothing was written."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    _marks, _memory, problem = statuspacket.load_state(root)
    if problem:
        return Found(
            lines=[problem],
            status="FAIL",
            fields={"requester": requester, "error": "bad-state"},
        ), None
    watch = statuspacket.resolve_watch(config, requester, repos_override, "")
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, or "
                f"name a pool in {statuspacket.CONFIG_REL} (a "
                "top-level repos: list, or the requester's own). "
                "A brief over an empty pool would say nothing, "
                "so nothing was gathered."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None

    gaps: list[str] = []
    per_repo: dict[str, dict] = {
        repo: {
            "repo": repo,
            "display": _display(repo),
            "window": None,
            "items": [],
            "notes": [],
        }
        for repo in watch.repos
    }
    other: list[dict] = []

    # The packet's lists — the brief's spine: the window and
    # the board-derived material, from the run's own output.
    packet_path, packet, packet_gap = _packet_candidate(root, watch)
    packet_info: dict = {"path": "", "generated_at": ""}
    if packet_gap:
        gaps.append(packet_gap)
    else:
        packet_info = {
            "path": str(packet_path),
            "generated_at": str(packet.get("generated_at") or ""),
        }
        sections = {
            section.get("repo"): section
            for section in packet.get("repos", [])
            if isinstance(section, dict)
        }
        for repo in watch.repos:
            entry = per_repo[repo]
            section = sections.get(repo)
            if section is None:
                gaps.append(
                    f"the packet carries no section for {repo} "
                    "— it was not in the pool the packet run "
                    "watched, so its lists are not material here"
                )
                continue
            if section.get("read") != "ok":
                gaps.append(
                    f"{repo}'s packet section records a failed "
                    f"read ({section.get('problem', '')}), so "
                    "its new/closed/merged lists are not "
                    "material here"
                )
                continue
            window = section.get("window") or {}
            entry["window"] = {
                "since": window.get("since"),
                "until": window.get("until"),
                "baseline": bool(window.get("baseline")),
            }
            if window.get("baseline"):
                entry["notes"].append(
                    "the packet run was this requester's "
                    "baseline for this repo — its delta lists "
                    "stand empty by the baseline discipline, "
                    "not as a record that nothing happened"
                )
            issues = section.get("issues") or {}
            prs = section.get("prs") or {}
            for brief in prs.get("merged") or []:
                entry["items"].append({
                    "text": f"PR #{brief['number']} merged — {brief['title']}",
                    "source": f"the packet's merged list for {repo}",
                })
            for brief in issues.get("closed") or []:
                entry["items"].append({
                    "text": f"issue #{brief['number']} closed — {brief['title']}",
                    "source": f"the packet's closed list for {repo}",
                })
            for brief in issues.get("new") or []:
                entry["items"].append({
                    "text": f"issue #{brief['number']} opened — {brief['title']}",
                    "source": f"the packet's new list for {repo}",
                })

    # The receipts batches — each declared file is one desk's
    # receipts for the period, by the channel's discipline.
    receipts_read: list[str] = []
    for raw in watch.receipts:
        path = _resolve(root, raw)
        if not path.is_file():
            gaps.append(
                f"the receipts batch {path} is not a file — "
                "the receipts source it declares could not "
                "be read"
            )
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            gaps.append(
                f"the receipts batch {path} cannot be read "
                "as UTF-8 text — the receipts source it "
                "declares could not be read"
            )
            continue
        receipts_read.append(str(path))
        for paragraph in parse_receipts(text):
            item = {"text": paragraph, "source": f"receipts batch {path}"}
            repo = _attribute(paragraph, watch.repos)
            if repo:
                per_repo[repo]["items"].append(item)
            else:
                other.append(item)

    # The checkpoint's Completed Work block — lifted, never
    # scraped, when the watch declares a checkpoint.
    checkpoint_info = ""
    if watch.checkpoint:
        path = _resolve(root, watch.checkpoint)
        checkpoint_info = str(path)
        if not path.is_file():
            gaps.append(
                f"the configured checkpoint {path} is not a "
                "file — its Completed Work block could not "
                "be read"
            )
        else:
            try:
                text = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError):
                gaps.append(
                    f"the configured checkpoint {path} cannot "
                    "be read as UTF-8 text — its Completed "
                    "Work block could not be read"
                )
            else:
                entries, entry_problem = parse_completed_work(text)
                if entry_problem:
                    gaps.append(entry_problem)
                else:
                    by_display = {
                        _display(repo): repo for repo in watch.repos
                    }
                    for name, work in entries:
                        item = {
                            "text": work,
                            "source": (
                                "the checkpoint's Completed Work "
                                f"block ({path})"
                            ),
                        }
                        repo = by_display.get(name)
                        if repo is not None:
                            per_repo[repo]["items"].append(item)
                        else:
                            other.append({
                                "text": f"{name} — {work}",
                                "source": item["source"],
                            })

    brief = {
        "requester": watch.requester,
        "packet": packet_info,
        "receipts": receipts_read,
        "receipts_declared": len(watch.receipts),
        "checkpoint": checkpoint_info,
        "repos": [per_repo[repo] for repo in watch.repos],
        "other": other,
        "gaps": gaps,
    }
    item_count = sum(len(e["items"]) for e in brief["repos"]) + len(other)
    lines = brief_lines(brief)
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "items": item_count,
        "gaps": len(gaps),
        "packet": packet_info["path"],
    }
    status = "PASS" if not gaps else "INFO"
    return Found(lines=lines, status=status, fields=fields), brief


def bullets_gather(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status bullets-gather``."""
    found, _brief = build_brief(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
