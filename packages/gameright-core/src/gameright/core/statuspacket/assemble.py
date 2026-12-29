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
from .clocks import _clock_line, _clocks, _digest_path, _packet_path, _read_finish
from .digest import digest_for_packet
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


def _assemble_packet(
    root: Path,
    config,
    watch,
    moment: datetime,
    dry_run: bool,
    active_work: list[tuple[str, str]] | None,
    next_steps: list[dict] | None,
    claims_ledger: bool,
    gauges: bool,
    clocks,
    tool,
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
    marks: dict,
    memory: dict,
    stamps: dict,
    per_requester: dict,
) -> tuple[Found, dict]:
    """Assemble the packet from the repo sections, attach the checks the caller
    asked for, write it and advance the watermarks, memory and run stamps."""
    packet = {
        "kind": PACKET_KIND,
        "version": PACKET_VERSION,
        "requester": watch.requester,
        "mode": watch.mode,
        "generated_at": _iso(moment),
        "clocks": clocks,
        "tool": tool,
        "posture": {
            "source_control": root_posture.source_control,
            "read_only": root_posture.read_only,
        },
        "repos": sections,
    }
    if active_work is not None:
        # The Active Work cross-check (issue #493): the caller
        # — the report, which lifted and validated the block
        # before generation — hands the block's entries in, and
        # the check is computed here, over this run's own repo
        # read plus one claims read per repo, so the packet
        # carries the verdicts beside the figures they judge.
        # The check consumes no delta window of its own: it
        # reads only, and the watermark movement below is the
        # packet's, exactly as a run without the check moves it.
        from .. import statusactive

        packet["active_work"] = statusactive.section_for_packet(
            active_work, sections, moment,
            {repo: watch.claims_form_for(repo) for repo in watch.repos},
        )
    if next_steps is not None:
        # The checkpoint mechanism gate (issue #505): the same
        # caller hands the checkpoint's parsed next steps in,
        # and the gate is computed here, over this run's own
        # repo read (the open sets and issue states above), the
        # claims read the cross-check already made when it
        # stands in the packet, and the substrate commands the
        # watch declares — so the packet carries the verdicts
        # beside the state they judge.
        from .. import statusmechanism

        packet["mechanisms"] = statusmechanism.section_for_packet(
            next_steps,
            sections,
            states_by_repo,
            packet.get("active_work"),
            watch.mechanisms,
            root,
            moment,
        )
    if claims_ledger:
        # The claims ledger (issue #508): the same caller
        # asks for it, and the ledger is computed here, over
        # this run's own repo read plus one claims read per
        # repo, so the packet carries the ledger beside the
        # boards it judges. It consumes no delta window of
        # its own: it reads only, and the watermark movement
        # below is the packet's, exactly as a run without the
        # ledger moves it.
        from .. import statusclaims

        packet["claims"] = statusclaims.section_for_packet(
            sections, moment,
            {repo: watch.claims_mode_for(repo) for repo in watch.repos},
            {repo: watch.claims_form_for(repo) for repo in watch.repos},
            watch.claims_domain,
        )
    if gauges:
        # The roadmap gauges (issue #511): the same caller
        # asks for them, and the cross-check is computed
        # here, over this run's own roadmap sections — the
        # badge read goes through the transport each
        # roadmap was read through, in this run — so the
        # packet carries the verdicts beside the figures
        # they judge. The repos whose roadmap read failed
        # (their watermarks are held below) are named to
        # the check, so it judges them unverified rather
        # than roadmap-less. It reads only, exactly as the
        # checks beside it do.
        from .. import statusgauges

        packet["gauges"] = statusgauges.section_for_packet(
            sections, config, watch, root, moment, held
        )
    fields: dict = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "read": len(read_ok),
        "failed": len(failed),
        "mode": watch.mode,
        "stamps_reused": len(reused_repos),
    }
    if dry_run:
        lines.append("dry run: the packet was built but nothing was written — no packet file, no watermark movement.")
        fields["advanced"] = 0
        fields["packet"] = ""
        status = "PASS" if read_ok else "INFO"
        return Found(lines=lines, status=status, fields=fields), packet

    out_path = _packet_path(root, watch, moment)
    packet_text = json.dumps(packet, indent=2) + "\n"
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(packet_text, encoding="utf-8")
    except OSError as exc:
        lines.append(
            f"the packet could not be written to {out_path} "
            f"({exc.strerror or exc}); no watermark moved."
        )
        fields["advanced"] = 0
        fields["packet"] = ""
        return Found(lines=lines, status="FAIL", fields=fields), packet
    fields["packet"] = str(out_path)

    # The digest (issue #2723): the report's ordinary read,
    # written beside the packet in the same act, derived whole
    # from the packet by a pure function — so its failure moves
    # nothing the packet's discipline owns: it names itself on
    # the run's face, and the digest is re-derivable from the
    # standing packet at any time.
    digest_path = _digest_path(out_path)
    digest_text = json.dumps(
        digest_for_packet(packet, packet_bytes=len(packet_text.encode("utf-8"))),
        indent=2,
    ) + "\n"
    try:
        digest_path.write_text(digest_text, encoding="utf-8")
        fields["digest"] = str(digest_path)
    except OSError as exc:
        fields["digest"] = ""
        fields["digest_error"] = str(exc.strerror or exc)
        lines.append(
            f"the digest could not be written to {digest_path} "
            f"({exc.strerror or exc}); the packet stands as the "
            "record, and the digest is re-derivable from it."
        )

    advanced = 0
    advancing = [repo for repo in read_ok if repo not in held]
    if advancing:
        per = dict(per_requester)
        for repo in advancing:
            # Each repo's watermark is its own read's finish
            # (issue #961), not the run's start: the windows
            # tile, with no interval between two runs claimed
            # by both or covered by neither.
            per[repo] = _iso(finish_by_repo.get(repo, moment))
            advanced += 1
        marks[watch.requester] = per
        # The roadmap memory advances with the watermarks, in the
        # same write: each advancing repo's figures from this run
        # become the baseline its next report's delta measures
        # from. A repo that did not advance keeps its remembered
        # figures, like its watermark.
        remembered = dict(memory.get(watch.requester, {}))
        by_repo = {section["repo"]: section for section in sections}
        for repo in advancing:
            roadmap = by_repo[repo].get("roadmap")
            if roadmap is not None:
                remembered[repo] = {
                    "done": roadmap["done"],
                    "total": roadmap["total"],
                    "percent": roadmap["percent"],
                }
        memory[watch.requester] = remembered
        # The run stamps save in the same write (issue #875):
        # each advancing repo's fresh stamp replaces its old
        # one; a repo that did not advance keeps its stamp,
        # like its watermark and its remembered figures.
        if pending_stamps:
            per_stamps = dict(stamps.get(watch.requester, {}))
            per_stamps.update(pending_stamps)
            stamps[watch.requester] = per_stamps
        try:
            save_state(root, marks, memory, stamps)
        except OSError as exc:
            lines.append(
                f"the packet was written to {out_path}, but the "
                f"watermark state could not be saved "
                f"({exc.strerror or exc}); the next run re-covers "
                "these windows."
            )
            fields["advanced"] = 0
            return Found(lines=lines, status="FAIL", fields=fields), packet
    fields["advanced"] = advanced
    lines.append(
        f"packet written to {out_path}"
        + (f"; digest written to {fields['digest']}" if fields.get("digest") else "")
        + f"; watermarks advanced for "
        f"{advanced} of {len(watch.repos)} repo(s)."
    )
    status = "PASS" if read_ok else "INFO"
    return Found(lines=lines, status=status, fields=fields), packet

