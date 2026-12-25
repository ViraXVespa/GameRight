from __future__ import annotations
import json
from datetime import date, datetime, timezone
from pathlib import Path
from .. import scenarioprofile
from ..found import (
    Found,
    _content_line,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _root,
    _yaml_scalar,
    parse_routes,
)
from .configkeys import CONFIG_REL, DEFAULT_REQUESTER, PACKET_KIND, PACKET_VERSION, _iso, _parse_ts
from . import clocks
from .roadmapdb import _db_repo_section
from .roadmapread import _read_repo
from .stamps import _stamp_from_section, _stamp_reuse
from .summaryline import _repo_summary_line
from .roadmapgithub import _roadmap_section
from .citations import _stamp_head_words
from .configparse import is_path_entry
from .config import load_config
from .state import load_stamps, load_state, save_state
from .watch import resolve_watch
from .posture import _repo_posture


def _read_repos(
    root: Path,
    config,
    watch,
    moment: datetime,
    now: datetime | None,
    per_requester: dict,
    stamps: dict,
    root_posture,
    sections: list[dict],
    states_by_repo: dict[str, dict],
    read_ok: list[str],
    failed: list[str],
    held: list[str],
    lines: list[str],
    finish_by_repo: dict[str, datetime],
    pending_stamps: dict[str, dict],
    reused_repos: list[str],
) -> None:
    """Read every repo in the watch pool into ``sections`` (issue #944 posture,
    stamp reuse and roadmap reads included), filling the lists and maps the
    packet assembly and the watermark write read afterwards."""
    from .. import statusdoors
    for repo in watch.repos:
        if watch.read_for(repo) == "db":
            since = _parse_ts(per_requester.get(repo, ""))
            (
                section, read_problem, issue_states, notes, roadmap_failed,
            ) = _db_repo_section(watch, repo, since, moment)
            if read_problem:
                failed.append(repo)
                section = {
                    "repo": repo, "read": "failed",
                    "problem": read_problem,
                }
                lines.append(
                    f"{repo}: not read — {read_problem}; "
                    "its watermark did not move."
                )
            else:
                read_ok.append(repo)
                states_by_repo[repo] = issue_states
                lines.append(
                    _repo_summary_line(repo, section, since) + "."
                )
                if roadmap_failed:
                    held.append(repo)
                    lines.append(
                        f"{repo}: its roadmap read from the domain "
                        "database failed, so its watermark did not "
                        "move — the next run re-covers the window."
                    )
            if not read_problem:
                finish = clocks._read_finish(now)
                finish_by_repo[repo] = finish
                section["window"]["until"] = _iso(finish)
            if notes:
                section["notes"] = notes
            sections.append(section)
            continue
        posture_state, posture_naming = _repo_posture(
                repo, root, config, root_posture
            )
        if posture_state != "github":
            failed.append(repo)
            section = {
                "repo": repo, "read": "posture",
                "problem": posture_naming,
            }
            lines.append(
                f"{repo}: not read — {posture_naming}; "
                "its watermark did not move."
            )
            sections.append(section)
            continue
        since = _parse_ts(per_requester.get(repo, ""))
        stamp = stamps.get(watch.requester, {}).get(repo)
        reused = (
            _stamp_reuse(root, config, watch, repo, stamp, since, moment)
            if stamp is not None
            else None
        )
        if reused is not None:
            # The stamp reuse (issue #875): the probes found
            # every input the stamped section rests on
            # unchanged, so the full read is not repeated —
            # the section is the stamp's, its window this
            # run's, and the reuse is named on the face. The
            # probes are this run's read of the repo, so its
            # stamp is the probes' finish (issue #961): they
            # verified coverage up to that instant.
            section, issue_states = reused
            finish = clocks._read_finish(now)
            finish_by_repo[repo] = finish
            if isinstance(section.get("window"), dict):
                # The reused section's window is this run's
                # (the reuse's own stated form), and its
                # close is this run's finish — the watermark
                # and the window must agree, or the span
                # between them is covered by neither window
                # and the tiling breaks on the reuse path.
                section["window"]["until"] = _iso(finish)
            read_ok.append(repo)
            states_by_repo[repo] = issue_states
            reused_repos.append(repo)
            lines.append(_repo_summary_line(repo, section, since) + ".")
            lines.append(
                f"{repo}: the full read was not repeated — the "
                f"run stamp of {stamp['run_at']} at "
                f"{_stamp_head_words(stamp['head'])} stands, "
                "its inputs probed unchanged."
            )
            sections.append(section)
            continue
        records: dict = {}
        section, read_problem, issue_states = _read_repo(
            repo, since, records
        )
        notes: list[str] = []
        if read_problem:
            failed.append(repo)
            section = {"repo": repo, "read": "failed", "problem": read_problem}
            lines.append(f"{repo}: not read — {read_problem}; its watermark did not move.")
        else:
            read_ok.append(repo)
            states_by_repo[repo] = issue_states
            section["read"] = "ok"
            section["window"] = {
                "since": _iso(since) if since is not None else None,
                "until": _iso(moment),
                "baseline": since is None,
            }
            # The door axis (issue #1228): the section's
            # counts resolved by door, derived from the
            # repo's own map and this same read's records,
            # attached before the run stamp is built so a
            # reused section carries its axis with it. The
            # axis is additive — its failure is a note on
            # the section, never a failed read.
            axis, axis_note = statusdoors.section_axis(
                root, config, repo, watch.read_for(repo),
                records, section,
            )
            if axis is not None:
                section["doors"] = axis
            if axis_note:
                notes.append(axis_note)
            roadmap, note, roadmap_failed = _roadmap_section(
                root, config, repo, moment.date(), watch.read_for(repo),
                issue_states, stamp,
            )
            if roadmap is not None:
                section["roadmap"] = roadmap
                # The run stamp (issue #875): a fresh
                # derivation's stamp is born this run (a
                # reused one already carries its birth run),
                # and the section as built here — before any
                # notes attach — is the stamp the next run
                # may stand on.
                entry = roadmap.get("stamp")
                if isinstance(entry, dict):
                    if entry.get("run_at") is None:
                        entry["run_at"] = _iso(moment)
                    if entry.get("reused"):
                        reused_repos.append(repo)
                    fresh_stamp = _stamp_from_section(
                        section, issue_states, moment
                    )
                    if fresh_stamp is not None:
                        pending_stamps[repo] = fresh_stamp
            if note:
                notes.append(note)
            if roadmap_failed:
                held.append(repo)
            if watch.read_for(repo) == "github" and repo in config.checkouts:
                notes.append(
                    f"the checkouts: entry for {repo} is not used "
                    "for its roadmap read: this run reads roadmaps "
                    "from GitHub (read: github), so the entry is "
                    "unnecessary while that source stands"
                )
            lines.append(_repo_summary_line(repo, section, since) + ".")
            if roadmap_failed:
                lines.append(
                    f"{repo}: its roadmap read from GitHub failed, "
                    "so its watermark did not move — the next run "
                    "re-covers the window."
                )
        if not read_problem:
            # The stamp rule (issue #961): this repo's read —
            # board and roadmap — has finished, so its window
            # closes at the finish and its watermark (below)
            # advances to it; the next window opens exactly
            # where this read's coverage ended.
            finish = clocks._read_finish(now)
            finish_by_repo[repo] = finish
            section["window"]["until"] = _iso(finish)
        if notes:
            section["notes"] = notes
        sections.append(section)
