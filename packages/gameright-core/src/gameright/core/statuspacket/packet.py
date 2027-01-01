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
from .clocks import _clock_line, _clocks, _packet_path, _read_finish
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
from .poolread import _read_repos
from .assemble import _assemble_packet


def build_packet(
    root: Path,
    *,
    requester: str = DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    mode_override: str = "",
    read_override: str = "",
    dry_run: bool = False,
    now: datetime | None = None,
    active_work: list[tuple[str, str]] | None = None,
    next_steps: list[dict] | None = None,
    claims_ledger: bool = False,
    gauges: bool = False,
) -> tuple[Found, dict | None]:
    """Build one packet over the resolved watch. Returns
    (Found, packet) — the packet dict is None when the run refused
    before building one (bad config, unreadable state, empty pool).

    The watermark for a repo advances to the instant that
    repo's own read finished (issue #961's stamp rule), and
    only for repos that read successfully, and only after the
    packet file is written — a failed read or a failed write
    leaves every window where it was. A failed GitHub roadmap
    read counts as a failed read for this purpose: the repo's
    issues/PRs still land in the packet, but its watermark stays,
    so the next run re-covers the window.

    The packet's ``clocks`` are computed from the pre-advance
    state, before any of it moves (see :func:`_clocks`), and the
    state save that advances the watermarks also records each
    advancing repo's roadmap figures in the roadmap memory and
    its fresh run stamp (issue #875), in the same write. A repo
    whose stored stamp's probes all answer *unchanged* is not
    read in full at all: its section is the stamp's, its
    watermark advances on the probes' evidence, and the packet
    names the stamp it reused.

    A caller carrying the checkpoint's Active Work entries
    (the report, which validated them before generation) gets
    the cross-check section beside the repo sections: see
    ``gameright.core.statusactive``. A plain packet run passes
    none and carries no such section.

    The same caller may carry the checkpoint's parsed next
    steps, and then the packet also carries the mechanism
    gate's section (``gameright.core.statusmechanism``, issue
    #505): each step's named mechanisms resolved against the
    boards this run read, the issue states it read beside
    them, and the substrate commands the watch declares. The
    gate reads only, exactly as the cross-check does.

    A caller asking for the claims ledger
    (``claims_ledger=True`` — the report, whose inputs are
    validated before generation) gets the ledger's section
    beside them (``gameright.core.statusclaims``, issue
    #508): every §3 claim on the watched boards, parsed and
    judged, from one claims read per repo. A repo whose
    claims mode is ``off`` (issue #680) is not read at all —
    its ledger entry names it off, never silently absent. The ledger needs
    no checkpoint input — its source is the boards alone —
    and it reads only, exactly as the checks beside it do.

    A caller asking for the gauges (``gauges=True`` — the
    same report) gets the gauges section beside them
    (``gameright.core.statusgauges``, issue #511): each
    repo's committed roadmap badge read through the same
    transport in this same run and compared against the
    figures above, and every configured checkout's state
    measured and named. The gauges read only, exactly as
    the checks beside them do."""
    moment = now if now is not None else datetime.now(timezone.utc)
    config, problems = load_config(root)
    if problems:
        return Found(
            lines=problems + ["Nothing was written."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    marks, memory, problem = load_state(root)
    if problem:
        return Found(
            lines=[problem],
            status="FAIL",
            fields={"requester": requester, "error": "bad-state"},
        ), None
    watch = resolve_watch(
        config, requester, repos_override, mode_override, read_override
    )
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, or "
                f"name a pool in {CONFIG_REL} (a top-level repos: "
                "list, or the requester's own). A packet over an "
                "empty pool would say nothing, so nothing was written."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None

    per_requester = marks.get(watch.requester, {})
    stamps = load_stamps(root)
    finish_by_repo: dict[str, datetime] = {}
    pending_stamps: dict[str, dict] = {}
    reused_repos: list[str] = []
    clocks = _clocks(watch, per_requester, moment)

    # The posture (issue #944): the running tree's recorded
    # posture governs the run — a block the reader cannot
    # read past refuses before anything is built; the
    # read-only posture makes the run a dry run, said on
    # its face; and each repo's own posture (below) governs
    # its board read.
    root_posture, posture_problem = scenarioprofile.recorded_posture(root)
    if posture_problem:
        return Found(
            lines=[posture_problem, "Nothing was written."],
            status="FAIL",
            fields={"requester": watch.requester, "error": "bad-posture"},
        ), None
    posture_forced_dry_run = False
    if root_posture.read_only and not dry_run:
        dry_run = True
        posture_forced_dry_run = True


    # The tool section (issue #566): the running package's own
    # provenance, computed once and carried in the packet and
    # the summary alike, so the lag is named wherever this
    # run's output is read.
    from .. import statusdoors, statustool

    tool = statustool.section_for_packet()
    sections: list[dict] = []
    states_by_repo: dict[str, dict] = {}
    read_ok: list[str] = []
    failed: list[str] = []
    held: list[str] = []
    lines: list[str] = [
        f"status packet for requester {watch.requester!r} "
        f"({watch.mode} mode, {len(watch.repos)} repo(s))",
        _clock_line(clocks),
        statustool.section_line(tool),
    ]
    if root_posture.source_control != "github" or root_posture.read_only:
        lines.append(
            "posture: source control "
            f"{root_posture.source_control}, read-only "
            f"{'on' if root_posture.read_only else 'off'} "
            "(recorded in SETUP_NOTES.md; issue #944)."
        )
    if posture_forced_dry_run:
        lines.append(
            "posture: the read-only posture is on, so this "
            "packet run is a dry run — nothing is written "
            "and no watermark moves."
        )
    _read_repos(
        root, config, watch, moment, now, per_requester, stamps, root_posture,
        sections, states_by_repo, read_ok, failed, held, lines,
        finish_by_repo, pending_stamps, reused_repos,
    )
    return _assemble_packet(
        root, config, watch, moment, dry_run, active_work, next_steps,
        claims_ledger, gauges, clocks, tool, root_posture, sections,
        states_by_repo, read_ok, failed, held, lines, finish_by_repo,
        pending_stamps, reused_repos, marks, memory, stamps, per_requester,
    )

def packet(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status packet``.

    The route's precondition stands first (GR #3038): the tree
    the running code stands in must stand at its recorded base,
    clean, or the run refuses here — before the build's first
    read, so a refused run writes nothing and no watermark
    moves. The check stands for a dry run too: a dry run still
    states the world its tree carries in its lines."""
    from .treecheck import standing_tree_refusal

    requester = str(getattr(ctx.args, "requester", "") or DEFAULT_REQUESTER)
    refusal = standing_tree_refusal()
    if refusal is not None:
        error, lines = refusal
        ctx.out.extend(lines)
        return "FAIL", {"requester": requester, "error": error}
    found, _packet = build_packet(
        _root(ctx),
        requester=requester,
        repos_override=getattr(ctx.args, "repo", None) or None,
        mode_override=str(getattr(ctx.args, "mode", "") or ""),
        read_override=str(getattr(ctx.args, "read", "") or ""),
        dry_run=bool(getattr(ctx.args, "dry_run", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
