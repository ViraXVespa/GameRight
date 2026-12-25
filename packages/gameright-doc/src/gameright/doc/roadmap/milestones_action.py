from __future__ import annotations
from pathlib import Path
from .. import roadmap_milestones
from gameright.core.found import (
    Found,
    _action_result,
    _content_line,
    _fail,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _missing_root,
    _pass,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from .issues_axes import _citation_what, _milestone_claims, _read_milestones, _taxonomy_sweep
from .board_read import _issue_record, _read_universe, _universe_info
from .write_actions import _load, _require_valid


def _milestones_info(lines: list[str], repo: str = "") -> Found:
    return _universe_info(
        lines, repo, created=0, renamed=0, assigned=0, findings=0
    )


def _do_milestones(root: Path, opts: dict) -> Found:
    """`milestones`: the native-field adoption (#836) — the one
    roadmap action that writes to GitHub. It reads the roadmap
    of record and the board through the drift read's `gh`
    discipline, computes the field the roadmap derives (one
    milestone per group, titled by the derived form; each open
    issue assigned to the milestone its roadmap tie names),
    and performs the acts that derivation settles: creating a
    milestone a group lacks, renaming one that claims a group
    under a stale title, assigning an issue from its tie. What
    the derivation cannot settle — a milestone no group names,
    an assignment with no tie — it names for a human, the way
    sync names its conflicts; it never deletes a milestone and
    never clears an assignment. Idempotent: a second run over
    an adopted board changes nothing and says so. The acts are
    verified by reading the board back before the verdict."""
    _path, _before, rm = _load(root)
    _require_valid(rm)
    dry_run = bool(opts.get("dry_run"))
    got = _read_universe(
        root, rm, opts, "milestone adoption",
        "; nothing was written", _milestones_info,
    )
    if isinstance(got, Found):
        return got
    repo, known, unreadable = got
    noun = rm.group_noun
    if not rm.groups():
        return _milestones_info([
            f"the roadmap declares no {noun}s on {repo}: there is "
            "no group for a milestone to carry. The milestone "
            "adoption changed nothing."
        ], repo)
    sweep_gap = _taxonomy_sweep(repo, known)
    board = _read_milestones(repo)
    if board is None:
        return _milestones_info([
            f"could not read the milestones of {repo} through "
            "`gh` (no network, or `gh` is not signed in). The "
            "milestone adoption was not run; nothing was written."
        ], repo)
    claims = _milestone_claims(rm)
    p = roadmap_milestones.plan(
        [(g.id, g.title) for g in rm.groups()], noun, board,
        claims, known,
    )
    findings = list(p.findings)
    for it in unreadable:
        what = _citation_what(it)
        findings.append(
            f"item {it.id} names {what}, which could not be "
            f"read on {repo} — its milestone agreement is "
            "unjudged, and no assignment was made from its tie"
        )
    if sweep_gap is not None:
        findings.append(
            f"the unfiltered issue read failed on {repo} "
            f"({sweep_gap}) — issues no item cites and no group "
            "label reaches were not judged for an assignment "
            "with no tie"
        )
    planned: list[str] = []
    for gid, title in p.creates:
        planned.append(
            f"create milestone {title!r} for {noun} {gid}"
        )
    for _number, old, new in p.renames:
        planned.append(f"rename milestone {old!r} to {new!r}")
    for num, gid, title in p.assigns:
        planned.append(
            f"assign issue #{num} to milestone {title!r} "
            f"(item {claims[num][0]} ties it to {noun} {gid})"
        )
    fields = {
        "repo": repo, "issues": len(known),
        "milestones": len(board), "created": 0, "renamed": 0,
        "assigned": 0, "findings": len(findings),
        "dry_run": dry_run, "changed": 0,
    }
    if dry_run:
        out: list[str] = []
        if planned:
            out.append(
                f"milestone adoption dry run against {repo}: "
                f"{len(planned)} act(s) would be performed "
                "(nothing was written):"
            )
            out += [f"- {line}" for line in planned]
        else:
            out.append(
                f"milestone adoption dry run against {repo}: the "
                "field already stands as the roadmap derives it "
                "— nothing would change"
            )
        if findings:
            out.append(
                f"{len(findings)} finding(s) for a human (the "
                "adoption reports these; it never resolves them):"
            )
            out += [f"- {line}" for line in findings]
        return _pass(out, **fields)
    applied: list[str] = []
    failed: list[str] = []
    numbers: dict[str, int] = dict(p.counterparts)
    gid_by_title = {
        roadmap_milestones.expected_title(g.id, g.title): g.id
        for g in rm.groups()
    }
    for gid, title in p.creates:
        raw = _gh_json(
            "api", f"repos/{repo}/milestones",
            "-f", f"title={title}",
            "-f", f"description={roadmap_milestones.DESCRIPTION}",
        )
        if isinstance(raw, dict) and isinstance(raw.get("number"), int):
            numbers[gid] = raw["number"]
            fields["created"] += 1
            applied.append(
                f"created milestone {title!r} for {noun} {gid} "
                f"(#{raw['number']})"
            )
        else:
            failed.append(
                f"creating the milestone for {noun} {gid} "
                f"(derived title {title!r}) failed through `gh` "
                "— the field was left as read"
            )
    for number, old, new in p.renames:
        raw = _gh_json(
            "api", f"repos/{repo}/milestones/{number}",
            "-X", "PATCH",
            "-f", f"title={new}",
            "-f", f"description={roadmap_milestones.DESCRIPTION}",
        )
        if isinstance(raw, dict):
            numbers[gid_by_title[new]] = number
            fields["renamed"] += 1
            applied.append(
                f"renamed milestone {old!r} to {new!r} (#{number})"
            )
        else:
            failed.append(
                f"renaming milestone {old!r} to {new!r} failed "
                "through `gh` — the field was left as read"
            )
    for num, gid, title in p.assigns:
        target = numbers.get(gid)
        if target is None:
            failed.append(
                f"issue #{num}'s assignment to {title!r} could "
                "not run: the milestone does not stand on the "
                "board"
            )
            continue
        raw = _gh_json(
            "api", f"repos/{repo}/issues/{num}",
            "-X", "PATCH", "-F", f"milestone={target}",
        )
        if isinstance(raw, dict):
            fields["assigned"] += 1
            applied.append(
                f"assigned issue #{num} to milestone {title!r} "
                f"(item {claims[num][0]} ties it to {noun} {gid})"
            )
        else:
            failed.append(
                f"assigning issue #{num} to milestone {title!r} "
                "failed through `gh` — the issue was left as read"
            )
    if applied:
        # Read-back: the verdict stands on the board as re-read,
        # not on the writes' own say-so.
        after = _read_milestones(repo)
        if after is None:
            failed.append(
                "the milestone read-back failed through `gh` — "
                "the applied acts stand unverified"
            )
        else:
            after_titles = {ms.number: ms.title for ms in after}
            for gid, number in numbers.items():
                want = roadmap_milestones.expected_title(
                    gid, rm.group_by_id(gid).title
                )
                if after_titles.get(number) != want:
                    failed.append(
                        f"read-back: {noun} {gid}'s milestone does "
                        f"not stand as {want!r} on {repo}"
                    )
            for num, _gid, title in p.assigns:
                rec = _issue_record(_gh_json(
                    "issue", "view", str(num), "--repo", repo,
                    "--json", "number,state,labels,title,milestone",
                ))
                if rec is None or rec[1]["milestone"] != title:
                    failed.append(
                        f"read-back: issue #{num} does not carry "
                        f"milestone {title!r} on {repo}"
                    )
    fields["changed"] = len(applied)
    out = []
    if applied:
        out.append(
            f"milestone adoption against {repo}: {len(applied)} "
            "act(s) performed and read back:"
        )
        out += [f"- {line}" for line in applied]
    else:
        out.append(
            f"the milestone field on {repo} already stands as "
            f"the roadmap derives it: {len(board)} milestone(s), "
            f"{len(known)} issue(s) read, nothing to create, "
            "rename or assign"
        )
    if findings:
        out.append(
            f"{len(findings)} finding(s) for a human (the "
            "adoption reports these; it never resolves them):"
        )
        out += [f"- {line}" for line in findings]
    if failed:
        out.append(
            f"{len(failed)} act(s) failed or stand unverified:"
        )
        out += [f"- {line}" for line in failed]
        return _fail(out, **fields)
    return _pass(out, **fields)
