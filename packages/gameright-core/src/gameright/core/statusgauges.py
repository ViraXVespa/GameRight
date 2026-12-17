"""The roadmap gauges, cross-checked at read time
(incorporation step 5, issue #511).

Two surfaces publish a repo's roadmap progress, and until
this check nothing reconciled them. The status packet
recomputes its figures in every run from the roadmap
source it reads — in github mode from the default branch,
with cited items' states derived from the run's own live
issue read. The badge — ``roadmap-badge.json``, the
shields.io endpoint the repo's front door displays — is a
committed copy, rendered by ``gameright doc roadmap
render`` from the source's stored states whenever someone
last ran the render. A closure moves the packet's figures
the moment it lands; the badge moves only when a re-render
is committed, and the owed re-render was carried as a
prose note, if it was carried at all. The pair derived
separately and diverged silently: measured on 2026-12-13,
before this check existed, DepthDriver's packet read 89
of 127 against its badge's 88 of 127, and WhatDwellsBelow's
15 of 50 against 14 of 50.

The cross-check is recompute-at-read: in the same run
that computes the packet's figures, the check reads the
committed badge through the same transport the roadmap
was read through (the GitHub contents API in github
mode, the configured checkout in checkout mode) and
compares the same quantity both surfaces count — the
counted items' done and total, which the packet's
summary mirrors from the roadmap model and the badge
counts by construction. Agreement is stated; a
divergence is **named on the packet's face** with both
figures and each surface's provenance, so the stale copy
is visible in the surface that reports progress, not
discovered by a reader comparing two pages. Where the
badge cannot be read in the same run — no badge is
committed on the surface the roadmap was read from, or
the read fails — the repo's gauge verdict is
``unmeasured`` with the reason named: no badge figure is
carried, and a stale figure is never presented as
current. A repo whose board could not be read is
``unverified``; a repo carrying no roadmap section has
nothing to gauge (``no-roadmap``).

The second gate is read-path honesty. The packet config
names local checkouts (``checkouts:`` in
design/status.yaml); under github read mode an entry is
dormant — the packet said so — but dormancy was silent
about the path itself: the hub's config names three
checkouts that do not exist on this machine, and nothing
said so until someone fell back to a local read and found
the path missing. The check names every configured
checkout's state on the packet's face, whatever the read
mode: ``missing`` (not a directory), ``unversioned`` (no
``.git`` — how far behind it stands cannot be measured),
``current`` (its HEAD is the default branch's head),
``behind`` (an ancestor of it, with the commit count),
``ahead`` (carrying commits the branch does not),
``diverged`` (both), or ``unmeasured`` (the comparison
could not be made — the remote head unread, the compare
unanswered — with the reason named). Behind-ness is
measured, never inferred from the HEAD sha alone: the
checkout's HEAD and the default branch's head are read
in the same run, and GitHub's compare counts the commits
between them.

Per repo the gauge verdict is ``agree``, ``diverged``,
``unmeasured``, ``no-roadmap`` or ``unverified``. The
section's state is ``diverged`` when any gauge diverges,
``partial`` when nothing diverged but a board went
unread, ``flagged`` when unmeasured gauges or named
read paths stand and nothing diverged, and ``sound``
otherwise. The check runs inside ``status report``'s code
path — the packet build computes the section after the
report's input validation — and standalone as
``gameright status gauges-check``, which reads the same
surfaces, writes nothing, moves no watermark (the state
file is never opened), and exits non-zero on a divergence
or on a board it could not read. A named read path or an
unmeasured gauge is a flag, not a failure: the gate's
failure mode was silence, and the check eliminates it by
construction — what it finds, it prints.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status gauges-check`` is a **read** — it writes nothing
and moves no watermark.
"""
from __future__ import annotations

import base64
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from . import reachability, scenarioprofile, statuspacket
from .found import Found, _git, _root
from .statuspacket import (
    CONFIG_REL,
    _gh_json,
    _gh_on_path,
    _iso,
)

BADGE_REL = "roadmap-badge.json"
_MESSAGE_RE = re.compile(r"^(\d+) of (\d+) done · (\d+)%$")

PROVENANCE = (
    "roadmap figures recomputed in this run from the "
    "read that produced the packet's roadmap sections; "
    "each repo's committed roadmap-badge.json read "
    "through the same transport in the same run (the "
    "GitHub contents API in github mode, the configured "
    "checkout in checkout mode) and compared on done "
    "and total; configured checkouts probed with git "
    "against the default branch's head read through "
    "`gh api` at {at}, the commits between counted by "
    "GitHub's compare"
)


# ---------------------------------------------------------------------------
# the badge — the committed gauge surface, parsed strictly.
# Pure over the file's text.
# ---------------------------------------------------------------------------


def parse_badge(text: object) -> tuple[dict | None, str]:
    """(badge, defect) for one roadmap-badge.json text: the
    render's figures — done, total, percent — out of the
    shields.io message (``<done> of <total> done ·
    <pct>%``), the one shape ``gameright doc roadmap
    render`` writes. Anything else is a defect in plain
    words: the check compares figures, and a badge it
    cannot parse is a badge it cannot compare — named,
    never guessed at."""
    if not isinstance(text, str):
        return None, "it is not text"
    try:
        data = json.loads(text)
    except ValueError:
        return None, "it is not JSON"
    if not isinstance(data, dict):
        return None, "it is not a JSON object"
    message = data.get("message")
    if not isinstance(message, str):
        return None, "it carries no message string"
    match = _MESSAGE_RE.match(message.strip())
    if match is None:
        return None, (
            f"its message ({message!r}) is not the "
            "render's '<done> of <total> done · <pct>%' "
            "shape"
        )
    done, total, percent = (int(group) for group in match.groups())
    return {"done": done, "total": total, "percent": percent}, ""


# ---------------------------------------------------------------------------
# the badge reads — the same transport the roadmap was read
# through, in the same run. Each returns (badge, state,
# detail): state read / absent / failed, absent claimed only
# from a listing that DID answer.
# ---------------------------------------------------------------------------


def _badge_absent_github(repo: str) -> bool:
    """Whether GitHub positively shows the repo carries no
    roadmap-badge.json at its root: the root listing answers
    without the file in it. A listing that does not answer
    proves nothing — absence is claimed only from an answer,
    exactly as the roadmap read claims it."""
    listing = _gh_json("api", f"repos/{repo}/contents")
    if isinstance(listing, list):
        return all(
            not (isinstance(entry, dict) and entry.get("name") == BADGE_REL)
            for entry in listing
        )
    return False


def _badge_read_github(repo: str) -> tuple[dict | None, str, str]:
    if not _gh_on_path():
        return None, "failed", (
            "the GitHub CLI (`gh`) is not on PATH; the "
            "badge read goes through it"
        )
    blob = _gh_json("api", f"repos/{repo}/contents/{BADGE_REL}")
    content = blob.get("content") if isinstance(blob, dict) else None
    if not isinstance(content, str) or (
        not content and isinstance(blob, dict) and blob.get("size")
    ):
        if _badge_absent_github(repo):
            return None, "absent", ""
        return None, "failed", (
            "the GitHub read of roadmap-badge.json failed "
            "(no network, or `gh` is not signed in)"
        )
    try:
        text = base64.b64decode(content).decode("utf-8-sig")
    except (ValueError, UnicodeDecodeError):
        return None, "failed", (
            "the GitHub read of roadmap-badge.json did not "
            "decode as UTF-8 text"
        )
    badge, defect = parse_badge(text)
    if defect:
        return None, "failed", (
            f"the committed roadmap-badge.json does not "
            f"parse: {defect}"
        )
    sha = blob.get("sha")
    if isinstance(sha, str) and sha:
        badge["sha"] = sha
    return badge, "read", ""


def _badge_read_checkout(checkout: Path) -> tuple[dict | None, str, str]:
    source = checkout / BADGE_REL
    if not source.exists():
        return None, "absent", ""
    try:
        text = source.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None, "failed", f"{source} cannot be read as UTF-8 text"
    badge, defect = parse_badge(text)
    if defect:
        return None, "failed", (
            f"the committed roadmap-badge.json does not "
            f"parse: {defect}"
        )
    return badge, "read", ""


# ---------------------------------------------------------------------------
# one repo's gauge — pure over the figures it is handed.
# ---------------------------------------------------------------------------


def gauge_entry(
    repo: str,
    roadmap: dict,
    badge: dict | None,
    badge_state: str,
    badge_detail: str,
) -> dict:
    """One repo's gauge verdict: the packet's recomputed
    figures beside the badge's, compared on done and
    total. The packet figure carries its source's words
    (the roadmap section's own provenance), so a named
    divergence says which copies disagree, not just that
    two numbers differ."""
    entry: dict = {
        "repo": repo,
        "packet": {
            "done": roadmap["done"],
            "total": roadmap["total"],
            "percent": roadmap["percent"],
        },
    }
    if "github" in roadmap:
        entry["packet_source"] = statuspacket._github_words(
            roadmap["github"]
        )
    elif "checkout" in roadmap:
        entry["packet_source"] = statuspacket._provenance_words(
            roadmap["checkout"]
        )
    if badge_state == "read" and badge is not None:
        carried = {
            "done": badge["done"],
            "total": badge["total"],
            "percent": badge["percent"],
        }
        if badge.get("sha"):
            carried["sha"] = badge["sha"]
        entry["badge"] = carried
        entry["verdict"] = (
            "agree"
            if (badge["done"], badge["total"])
            == (roadmap["done"], roadmap["total"])
            else "diverged"
        )
    else:
        entry["verdict"] = "unmeasured"
        entry["reason"] = (
            "the repo carries no committed roadmap-badge.json "
            "on the surface its roadmap was read from, so "
            "there is no second figure to reconcile against"
            if badge_state == "absent"
            else badge_detail
        )
    return entry


# ---------------------------------------------------------------------------
# the configured checkouts — each one's state, measured.
# ---------------------------------------------------------------------------


def _resolve_checkout(root: Path, raw: str) -> Path:
    """A configured checkout path as the packet resolves
    it: ``~`` expanded, a relative path standing on the
    root, resolved."""
    checkout = Path(raw).expanduser()
    if not checkout.is_absolute():
        checkout = root / checkout
    return checkout.resolve()


def _remote_head(repo: str) -> tuple[str | None, str | None, str]:
    """(ref, sha, problem): the repo's default branch and
    its head commit, read through the same `gh` seam as
    every board read. A read that does not answer is a
    problem in plain words — the comparison then reads
    unmeasured, never guessed."""
    if not _gh_on_path():
        return None, None, (
            "the GitHub CLI (`gh`) is not on PATH; the "
            "default branch's head is read through it"
        )
    info = _gh_json("api", f"repos/{repo}")
    ref = info.get("default_branch") if isinstance(info, dict) else None
    if not isinstance(ref, str) or not ref:
        return None, None, _unanswered(
            f"GitHub did not name {repo}'s default branch"
        )
    commit = _gh_json("api", f"repos/{repo}/commits/{ref}")
    sha = commit.get("sha") if isinstance(commit, dict) else None
    if not isinstance(sha, str) or not sha:
        return ref, None, _unanswered(
            f"GitHub did not answer the head of {repo}'s "
            f"{ref} branch"
        )
    return ref, sha, ""


def _unanswered(problem: str) -> str:
    """A board read that did not answer, with its cause
    named when the cause is the offline posture (issue
    #948): the problem keeps its own words and gains the
    posture's, so the gauge's unmeasured reads as the one
    shared condition instead of a per-repo mystery. A read
    that fails while the network answers keeps the problem
    as it stands — the posture is named when it is the
    cause, not as a guess at one."""
    if reachability.offline():
        return f"{problem} — {reachability.posture_line()}"
    return problem


def _compare_counts(
    repo: str, base: str, head: str
) -> tuple[int, int] | None:
    """(ahead, behind) of ``base`` relative to ``head`` —
    how many commits base carries that head does not, and
    how many head carries that base does not — from
    GitHub's compare. None when the compare does not
    answer with both counts."""
    data = _gh_json("api", f"repos/{repo}/compare/{base}...{head}")
    if not isinstance(data, dict):
        return None
    ahead, behind = data.get("ahead_by"), data.get("behind_by")
    if not isinstance(ahead, int) or not isinstance(behind, int):
        return None
    return ahead, behind


def checkout_state(
    root: Path,
    repo: str,
    raw_path: str,
    remote: tuple[str | None, str | None, str],
) -> dict:
    """One configured checkout's state, measured: the
    path's existence, its HEAD, and — when both heads are
    known and differ — the compare's counts between them.
    A state the probes cannot reach is ``unmeasured`` with
    its reason; the path is named either way, which is
    the gate: a configured read path is never silent."""
    path = _resolve_checkout(root, raw_path)
    entry: dict = {
        "repo": repo, "path": raw_path, "resolved": str(path),
    }
    if not path.is_dir():
        entry["state"] = "missing"
        return entry
    if not (path / ".git").exists():
        entry["state"] = "unversioned"
        return entry
    code, out, _err = _git(path, "rev-parse", "HEAD", timeout=30)
    head = out.strip() if code == 0 else ""
    if not head:
        entry["state"] = "unmeasured"
        entry["reason"] = "git could not read the checkout's HEAD"
        return entry
    entry["head"] = head
    ref, remote_sha, problem = remote
    if ref:
        entry["ref"] = ref
    if problem or not remote_sha:
        entry["state"] = "unmeasured"
        entry["reason"] = problem or (
            f"the head of {repo}'s default branch is unknown"
        )
        return entry
    entry["remote_head"] = remote_sha
    if head == remote_sha:
        entry["state"] = "current"
        return entry
    counts = _compare_counts(repo, head, remote_sha)
    if counts is None:
        entry["state"] = "unmeasured"
        entry["reason"] = (
            "GitHub's compare of the checkout's HEAD "
            "against the default branch's head did not "
            "answer with both counts"
        )
        return entry
    ahead, behind = counts
    entry["ahead"] = ahead
    entry["behind"] = behind
    if behind and not ahead:
        entry["state"] = "behind"
    elif ahead and not behind:
        entry["state"] = "ahead"
    elif ahead and behind:
        entry["state"] = "diverged"
    else:
        entry["state"] = "unmeasured"
        entry["reason"] = (
            "the compare answered no commits between two "
            "different heads, which cannot be reconciled"
        )
    return entry


# ---------------------------------------------------------------------------
# the section — pure over the gauges and checkout states it
# is handed.
# ---------------------------------------------------------------------------


def compute_section(
    gauges: list[dict], checkouts: list[dict], moment: datetime
) -> dict:
    """The packet's ``gauges`` section. Its state is
    ``diverged`` when any gauge diverges, ``partial``
    when nothing diverged but a board went unread,
    ``flagged`` when unmeasured gauges or named read
    paths stand and nothing diverged, and ``sound``
    otherwise — every gauge agreeing and every configured
    checkout current (or none configured)."""
    counts = {
        "agree": 0, "diverged": 0, "unmeasured": 0,
        "no_roadmap": 0, "unverified": 0,
        "checkouts_named": len(checkouts),
        "checkouts_flagged": 0,
    }
    for entry in gauges:
        verdict = entry["verdict"]
        key = "no_roadmap" if verdict == "no-roadmap" else verdict
        counts[key] += 1
    for entry in checkouts:
        if entry["state"] != "current":
            counts["checkouts_flagged"] += 1
    if counts["diverged"]:
        state = "diverged"
    elif counts["unverified"]:
        state = "partial"
    elif counts["unmeasured"] or counts["checkouts_flagged"]:
        state = "flagged"
    else:
        state = "sound"
    return {
        "state": state,
        "repos": gauges,
        "checkouts": checkouts,
        "counts": counts,
        "provenance": PROVENANCE.format(at=_iso(moment)),
    }


def section_for_packet(
    sections: list[dict],
    config: statuspacket.Config,
    watch: statuspacket.Watch,
    root: Path,
    moment: datetime,
    roadmap_failed: list[str] | tuple[str, ...] = (),
) -> dict:
    """The gauges section for one packet build: one badge
    read per repo whose packet read succeeded, through
    the transport that repo's roadmap was read through,
    and one state per configured checkout among the
    watched repos. A repo whose packet read failed, or
    whose roadmap read failed, is judged unverified —
    the check names the unknown, never a zero."""
    gauges: list[dict] = []
    for section in sections:
        repo = section["repo"]
        if section.get("read") != "ok":
            gauges.append(
                {
                    "repo": repo,
                    "verdict": "unverified",
                    "problem": section.get("problem", ""),
                }
            )
            continue
        roadmap = section.get("roadmap")
        if roadmap is None:
            if repo in roadmap_failed:
                gauges.append(
                    {
                        "repo": repo,
                        "verdict": "unverified",
                        "problem": (
                            "the repo's roadmap read failed "
                            "in this run, so there is no "
                            "recomputed figure to gauge"
                        ),
                    }
                )
            else:
                gauges.append({"repo": repo, "verdict": "no-roadmap"})
            continue
        if watch.read_for(repo) == "github":
            badge, state, detail = _badge_read_github(repo)
        else:
            raw = config.checkouts.get(repo)
            if not raw:
                badge, state, detail = None, "failed", (
                    f"no local checkout is configured for "
                    f"{repo} in {CONFIG_REL} (checkouts:), "
                    "so its badge cannot be read from the "
                    "surface its roadmap was read from"
                )
            else:
                badge, state, detail = _badge_read_checkout(
                    _resolve_checkout(root, raw)
                )
        gauges.append(gauge_entry(repo, roadmap, badge, state, detail))
    checkouts: list[dict] = []
    remotes: dict[str, tuple[str | None, str | None, str]] = {}
    posture, _posture_problem = scenarioprofile.recorded_posture(root)
    for repo in watch.repos:
        raw = config.checkouts.get(repo)
        if raw is None and statuspacket.is_path_entry(repo):
            # A path entry's checkout is the path itself
            # (issue #944): its local gauges read there.
            raw = repo
        if raw is None:
            continue
        # The remote head is read only for a checkout that
        # can stand against it — a git checkout. A missing
        # or unversioned path is named from the filesystem
        # alone, and no GitHub call is spent on it. Under a
        # non-GitHub source-control posture (issue #944) no
        # GitHub read stands against the checkout at all:
        # the comparison reads unmeasured-by-posture, in
        # the same words as any unread remote.
        path = _resolve_checkout(root, raw)
        remote: tuple[str | None, str | None, str] = (None, None, "")
        if path.is_dir() and (path / ".git").exists():
            if posture.source_control != "github":
                remote = (None, None, (
                    "the tree's source-control posture is "
                    f"{posture.source_control} (recorded in "
                    "SETUP_NOTES.md), so no GitHub read stands "
                    "against the checkout"
                ))
            else:
                if repo not in remotes:
                    remotes[repo] = _remote_head(repo)
                remote = remotes[repo]
        checkouts.append(checkout_state(root, repo, raw, remote))
    return compute_section(gauges, checkouts, moment)


# ---------------------------------------------------------------------------
# the section's plain-words lines, for the report's Active
# Work area and the standalone run alike.
# ---------------------------------------------------------------------------


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def _short(sha: str) -> str:
    return sha[:12]


def section_lines(section: dict) -> list[str]:
    """The gauges' plain-words lines: every divergence
    named with both figures and their provenance, every
    unmeasured gauge named with its reason, every
    configured read path named with its state — and the
    sound state stated as itself. Agreement needs no
    line of its own; the closing line states it."""
    lines: list[str] = []
    for entry in section["repos"]:
        name = _display(entry["repo"])
        verdict = entry["verdict"]
        if verdict == "diverged":
            packet, badge = entry["packet"], entry["badge"]
            source = entry.get("packet_source", "the packet's read")
            lines.append(
                f"Gauges check: {name}'s roadmap figures "
                f"disagree — the packet reads {packet['done']} "
                f"of {packet['total']} done "
                f"({packet['percent']}%) from {source}, but "
                f"the committed badge says {badge['done']} of "
                f"{badge['total']} done ({badge['percent']}%). "
                "The badge is a committed copy, rendered by "
                "`gameright doc roadmap render` from the "
                "source's stored states; the packet's figures "
                "are recomputed in this run. The two surfaces "
                "derive separately, and nothing reconciled "
                "them before this check."
            )
        elif verdict == "unmeasured":
            lines.append(
                f"Gauges check: {name}'s gauge is UNMEASURED "
                f"— {entry['reason']}; no badge figure is "
                "carried for it."
            )
        elif verdict == "unverified":
            lines.append(
                f"Gauges check: {name}'s board could not be "
                f"read ({entry.get('problem', '')}), so its "
                "gauge is unverified — the check cannot say "
                "whether its surfaces agree."
            )
    for entry in section["checkouts"]:
        name = _display(entry["repo"])
        state = entry["state"]
        path = entry["path"]
        if state == "missing":
            lines.append(
                f"Read paths: the configured checkout for "
                f"{name} — {path} — does not exist on this "
                "machine. In checkout read mode its roadmap "
                "would not be read; under github mode the "
                "entry is dormant, and it is named here so "
                "the dormancy is not silent."
            )
        elif state == "unversioned":
            lines.append(
                f"Read paths: the configured checkout for "
                f"{name} — {path} — is not a git checkout, "
                "so how far behind it stands cannot be "
                "measured; a checkout read from it would "
                "stand on an unversioned copy."
            )
        elif state == "behind":
            lines.append(
                f"Read paths: the configured checkout for "
                f"{name} — {path} — stands at "
                f"{_short(entry['head'])}, {entry['behind']} "
                f"commit(s) behind {entry['ref']}@"
                f"{_short(entry['remote_head'])}: a checkout "
                "read from it would report old progress."
            )
        elif state == "ahead":
            lines.append(
                f"Read paths: the configured checkout for "
                f"{name} — {path} — stands at "
                f"{_short(entry['head'])}, {entry['ahead']} "
                f"commit(s) ahead of {entry['ref']}@"
                f"{_short(entry['remote_head'])}: a checkout "
                "read from it would report progress the "
                "default branch does not carry."
            )
        elif state == "diverged":
            lines.append(
                f"Read paths: the configured checkout for "
                f"{name} — {path} — has diverged from "
                f"{entry['ref']}: {entry['ahead']} commit(s) "
                f"ahead, {entry['behind']} behind "
                f"({_short(entry['remote_head'])}): a "
                "checkout read from it would report a "
                "different tree's progress."
            )
        elif state == "unmeasured":
            lines.append(
                f"Read paths: how the configured checkout "
                f"for {name} — {path} — stands could not be "
                f"measured: {entry['reason']}."
            )
    counts = section["counts"]
    state = section["state"]
    if state == "sound":
        if section["checkouts"]:
            lines.append(
                "Gauges check: every watched repo's badge "
                "agrees with the packet's recomputed "
                "figures, and every configured checkout "
                "stands current — the gauges are sound."
            )
        else:
            lines.append(
                "Gauges check: every watched repo's badge "
                "agrees with the packet's recomputed "
                "figures, and no checkout is configured "
                "for the watched repos — the gauges are "
                "sound."
            )
    elif state == "diverged":
        lines.append(
            "Gauges check: the divergences above stand on "
            "the packet's face — a badge that disagrees "
            "with the recomputed figures is a stale copy "
            "until a re-render lands."
        )
    elif state == "flagged":
        lines.append(
            "Gauges check: no gauge that could be read "
            "disagrees; the unmeasured gauges and read "
            "paths above are named, not carried silently."
        )
    else:
        lines.append(
            "Gauges check: every board that could be read "
            "agrees with the lines above; the boards that "
            "could not be read are named there."
        )
    return lines


# ---------------------------------------------------------------------------
# the standalone run — the same surfaces, no packet, no
# watermark. The driver and the heartbeat gate on its exit.
# ---------------------------------------------------------------------------


def run_gauges_check(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. The
    inputs are validated exactly as the packet validates
    them — a config problem, an empty repo pool — and
    each refuses in plain words before any surface is
    read. Nothing is written and no watermark moves: the
    watermark file is not even opened. The run fails on
    a divergence or on a board it could not read; a
    named read path or an unmeasured gauge alone never
    fails it."""
    moment = now if now is not None else datetime.now(timezone.utc)
    config, problems = statuspacket.load_config(root)
    if problems:
        return Found(
            lines=problems + ["The check did not run."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    watch = statuspacket.resolve_watch(
        config, requester, repos_override, "", ""
    )
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, "
                f"or name a pool in {CONFIG_REL}. "
                "A check over an empty pool would say nothing, "
                "so the check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None
    sections: list[dict] = []
    roadmap_failed: list[str] = []
    posture, _posture_problem = scenarioprofile.recorded_posture(root)
    posture_line = None
    if posture.source_control != "github":
        posture_line = (
            "posture: this tree's source-control posture is "
            f"{posture.source_control} (recorded in SETUP_NOTES.md), "
            "so the GitHub-derived gauges read unmeasured-by-posture "
            "and the checkout gauges read from the filesystem alone "
            "(issue #944)."
        )
    for repo in watch.repos:
        if posture.source_control != "github":
            sections.append({
                "repo": repo,
                "read": "posture",
                "problem": (
                    "the tree's source-control posture is "
                    f"{posture.source_control} (recorded in "
                    "SETUP_NOTES.md), so the repo's board is not "
                    "read from GitHub (issue #944)"
                ),
            })
            continue
        read_section, problem, issue_states = statuspacket._read_repo(
            repo, None
        )
        if problem:
            sections.append(
                {"repo": repo, "read": "failed", "problem": problem}
            )
            continue
        roadmap, _note, failed = statuspacket._roadmap_section(
            root, config, repo, moment.date(),
            watch.read_for(repo), issue_states,
        )
        entry = {"repo": repo, "read": "ok"}
        if roadmap is not None:
            entry["roadmap"] = roadmap
        if failed:
            roadmap_failed.append(repo)
        sections.append(entry)
    section = section_for_packet(
        sections, config, watch, root, moment, roadmap_failed
    )
    counts = section["counts"]
    lines = [
        f"gauges check for requester {watch.requester!r} "
        f"({len(watch.repos)} repo(s), {counts['agree']} "
        "gauge(s) agreeing, "
        f"{counts['checkouts_named']} configured "
        "checkout(s) named)",
    ]
    if posture_line is not None:
        lines.insert(0, posture_line)
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = (
        "PASS" if section["state"] in ("sound", "flagged") else "FAIL"
    )
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "state": section["state"],
        "diverged": counts["diverged"],
        "unmeasured": counts["unmeasured"],
        "checkouts_flagged": counts["checkouts_flagged"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def gauges_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status gauges-check``."""
    found, _section = run_gauges_check(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
