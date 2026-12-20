"""The Active Work cross-check: the checkpoint's block against
the live boards (incorporation step 1, issue #493).

``gameright status report`` lifts the driver checkpoint's
machine-lifted Active Work block and renders it; until this
check, nothing compared the block with the boards it claims to
describe — a stream could be named with no work standing
behind it, and a stream with live work could go unnamed, and
neither showed anywhere. The check runs both directions:

- **named ⇒ live** — every stream the block names has live
  work on its board;
- **live ⇒ named** — every stream with live work is named in
  the block.

**Live work** is defined mechanically, so the check never
stands on a judgment: a stream's repo has at least one open
PR, or at least one open issue carrying a live claim. A claim
is a comment in the contributor protocol's §3 grammar — it
opens with ``/claim`` and carries ``Agent:`` / ``Row:`` /
``Date:`` lines — and it is live while the protocol's expiry
leaves it standing: a claim with no PR and no progress note
within 2 hours lapses (§3, claim expiry — the standing
term is the Author's 2-hour expiry, restored on issue
#1460; the protocol's written figure was 48 hours until
her word replaced it). This reader
measures the progress-note half from the board: the standing
(latest) claim's last activity is the later of the claim
itself and any comment standing after it on the issue, and
the claim is live while that activity is within 2 hours.
The PR half is the named simplification: a claim kept alive
only by a PR, with no comment activity inside 2 hours,
reads as lapsed here — PR linkage is the claims ledger's
computation (incorporation step 3), not this check's. A
holder's release is likewise not parsed here: the
release grammar stands in the claims ledger since issue
#681, and this check — which asks only whether a stream
has shown live work — still reads the released claim
live until it lapses. The exact reader is the ledger;
this reader stays loose, and says so.

On an assignment-form board (issue #1460) the loose read
is looser still, and stated: a live claim is an open
issue carrying an assignee whose board record moved
within the lapse window. The assignment field names no
holder and the journal is not read here — the ledger is
that form's exact reader; this check needs only the
live-work fact.

The check runs inside ``status report``'s code path — the
report passes the block's entries to the packet build, which
computes this section from the same repo read and one claims
read per repo, after the report's input validation, so a
broken checkpoint still refuses before any delta window is
consumed — and standalone as ``gameright status
active-check``, which reads the same inputs and boards,
writes nothing, moves no watermark, and exits non-zero on a
mismatch. The packet section is the structured record (per-
stream verdicts, the counts behind them, the read's
provenance); the rendered report prints any mismatch as
plain-words lines in its Active Work area. Neither form ever
passes silently or vacuously: a board that could not be read
is a named unknown, never a zero, and nothing named with
nothing live anywhere is the named **idle** state, stated as
such.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status active-check`` is a **read** — it writes nothing and
moves no watermark.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import statuspacket
from .found import Found, _root, github_stand_down
from .statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts

LAPSE = timedelta(hours=2)
_CLAIM_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# The claims sweep's marker (issue #837): the sweep's own
# comments carry a hidden marker naming the act they
# record, and they are machinery, not progress — a lapse
# note counted as activity would revive the very hold it
# names as lapsed. Both claims readers therefore stand
# marked comments outside the activity computation
# entirely: they are no claim, no release, and no
# activity. The marker is defined here, in the family's
# base reader, and the ledger (`statusclaims`) and the
# sweep (`statusclaimssweep`) read it from here.
SWEEP_MARK = "gr-claims-sweep"
_SWEEP_MARKER = re.compile(
    r"<!--\s*" + SWEEP_MARK + r":(\w+)((?:\s+\w+=\S+)*)\s*-->"
)


def sweep_marker(body: object) -> tuple[str, dict] | None:
    """One comment's claims-sweep marker: (kind, fields)
    when the comment carries one, else None. The kinds
    and fields are the sweep's own record (`lapsed`,
    `collision`; `collisionlift` stands in older
    comments from before its cut, issue #1369); the
    readers here judge only that the marker stands,
    never what it says."""
    if not isinstance(body, str):
        return None
    m = _SWEEP_MARKER.search(body)
    if not m:
        return None
    return m.group(1), dict(
        pair.split("=", 1) for pair in m.group(2).split()
    )

PROVENANCE = (
    "boards read through `gh` at {at}: open PRs from the "
    "packet's repo read; claims from `gh issue list --state "
    "open --json number,comments`, parsed in the contributor "
    "protocol §3 grammar (a comment opening /claim, with "
    "Agent:/Row:/Date: lines), a claim live while its last "
    "comment activity stands within 2 hours (protocol §3 "
    "expiry, the progress-note half; a claim kept alive only "
    "by a PR reads as lapsed here — PR linkage is the claims "
    "ledger's computation, not this check's)"
)


# ---------------------------------------------------------------------------
# the §3 claim grammar and the lapse read.
# ---------------------------------------------------------------------------


def parse_claim(body: object) -> dict | None:
    """One comment's claim, in the protocol §3 grammar, or
    None when the comment carries none. The comment must open
    with ``/claim`` (its first non-blank line) and carry a
    ``Date:`` line naming a real YYYY-MM-DD date; the
    ``Agent:`` line is recorded when it stands. The ``Row:``
    line is part of the grammar but nothing here judges it,
    so it is not required of a comment this reader counts."""
    if not isinstance(body, str):
        return None
    lines = [line.strip() for line in body.splitlines()]
    lines = [line for line in lines if line]
    if not lines or lines[0] != "/claim":
        return None
    agent = ""
    date_text = ""
    for line in lines[1:]:
        if line.startswith("Agent:"):
            agent = line.partition(":")[2].strip()
        elif line.startswith("Date:"):
            date_text = line.partition(":")[2].strip()
    if not _CLAIM_DATE_RE.fullmatch(date_text):
        return None
    try:
        datetime.strptime(date_text, "%Y-%m-%d")
    except ValueError:
        return None
    return {"agent": agent, "date": date_text}


def _comment_moment(rec: dict) -> datetime | None:
    return _parse_ts(rec.get("createdAt"))


def live_claim(
    comments: object, moment: datetime
) -> dict | None:
    """One open issue's live claim, or None. ``comments`` is
    the issue's comment records as gh returns them (``body``
    and ``createdAt``). The standing claim is the latest one
    (§3: first claim wins while it stands; a later claim on a
    lapsed issue is the standing one, and either way an
    earlier claim's window closed first). Its last activity
    is the later of the claim itself and any comment standing
    after it on the issue — a progress note, in the board's
    own record; the claims sweep's marked comments are
    machinery, not progress, and never count (see
    :data:`SWEEP_MARK`). The claim is live while that activity is
    within :data:`LAPSE` of the run instant, the boundary
    included: a claim exactly 2 hours old has had its
    2 hours, not more."""
    if not isinstance(comments, list):
        return None
    records = [rec for rec in comments if isinstance(rec, dict)]
    claims: list[tuple[datetime, dict]] = []
    instants: list[datetime] = []
    for rec in records:
        instant = _comment_moment(rec)
        if instant is None:
            continue
        if sweep_marker(rec.get("body")) is not None:
            # The claims sweep's own comment: its act
            # record, not activity (see SWEEP_MARK).
            continue
        instants.append(instant)
        parsed = parse_claim(rec.get("body"))
        if parsed is not None:
            claims.append((instant, parsed))
    if not claims:
        return None
    claimed_at, parsed = max(claims, key=lambda pair: pair[0])
    last_activity = max([claimed_at] + [t for t in instants if t >= claimed_at])
    if moment - last_activity > LAPSE:
        return None
    return {
        "agent": parsed["agent"],
        "date": parsed["date"],
        "claimed_at": _iso(claimed_at),
        "last_activity": _iso(last_activity),
    }


def _read_claims(
    repo: str, moment: datetime, form: str = "comment"
) -> tuple[list[dict] | None, str]:
    """(live claims, problem) for one repo's open issues:
    one entry per open issue carrying a live claim, naming
    the issue. A failed read is a problem and no list — the
    check names the unknown rather than reading silence as
    zero claims.

    On an assignment-form board (issue #1460), the live
    claim is read loosely from the board itself: an issue
    carrying an assignee whose record moved within the
    lapse window. The exact holder and hold state belong
    to the claims ledger's journal-backed read; this
    section needs only whether live work stands, so the
    proxy is stated rather than hidden."""
    if not _gh_on_path():
        return None, (
            "the GitHub CLI (`gh`) is not on PATH; the check "
            "reads issue records through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    fields = (
        "number,assignees,updatedAt"
        if form == "assignment"
        else "number,comments"
    )
    records = _gh_json(
        "issue", "list", "--repo", repo, "--state", "open",
        "--limit", "1000", "--json", fields,
    )
    if not isinstance(records, list):
        source = (
            "issue assignments" if form == "assignment" else "issue comments"
        )
        return None, (
            f"could not read {source} from {repo} "
            "through `gh` (no network, or `gh` is not signed in)"
        )
    claims: list[dict] = []
    for rec in _entries(records):
        if form == "assignment":
            assignees = rec.get("assignees")
            updated = _parse_ts(rec.get("updatedAt"))
            if (
                not isinstance(assignees, list)
                or not assignees
                or updated is None
                or moment - updated > LAPSE
            ):
                continue
            claim = {
                "agent": "",
                "date": updated.date().isoformat(),
                "claimed_at": _iso(updated),
                "last_activity": _iso(updated),
            }
        else:
            claim = live_claim(rec.get("comments"), moment)
        if claim is not None:
            claims.append({"issue": rec["number"], **claim})
    claims.sort(key=lambda entry: entry["issue"])
    return claims, ""


# ---------------------------------------------------------------------------
# the check itself — pure over the boards it is handed.
# ---------------------------------------------------------------------------


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def compute_section(
    named: list[str],
    boards: list[dict],
    moment: datetime,
) -> dict:
    """The packet's ``active_work`` section, from the block's
    named streams and one board record per watched repo:
    ``{"repo", "open_prs", "live_claims", "problem"}``, a
    None count/list marking the half that could not be read.

    Per stream the verdict is one of ``ok`` (named, live),
    ``named-not-live``, ``live-not-named``, ``quiet`` (neither
    named nor live), ``named-unverified`` / ``unverified``
    (the board could not be read, so the check cannot say),
    and ``named-not-watched`` for a block entry no watched
    repo carries. The section's state is ``mismatch`` when any
    direction fails on read data, ``partial`` when nothing
    failed but some board went unread, ``idle`` when nothing
    is named and nothing is live anywhere, and ``match``
    otherwise."""
    named_set = list(dict.fromkeys(named))
    streams: list[dict] = []
    watched_names: set[str] = set()
    for board in boards:
        repo = board["repo"]
        name = _display(repo)
        watched_names.add(name)
        open_prs = board.get("open_prs")
        claims = board.get("live_claims")
        problem = board.get("problem") or ""
        is_named = name in named_set
        live = bool(
            (open_prs or 0) > 0 or (claims and len(claims) > 0)
        )
        known = open_prs is not None and claims is not None
        if live:
            verdict = "ok" if is_named else "live-not-named"
        elif not known:
            verdict = "named-unverified" if is_named else "unverified"
        else:
            verdict = "named-not-live" if is_named else "quiet"
        stream: dict = {
            "repo": repo,
            "name": name,
            "named": is_named,
            "open_prs": open_prs,
            "live_claims": len(claims) if claims is not None else None,
            "claims": claims or [],
            "verdict": verdict,
        }
        if problem:
            stream["problem"] = problem
        streams.append(stream)
    for name in named_set:
        if name not in watched_names:
            streams.append(
                {
                    "repo": "",
                    "name": name,
                    "named": True,
                    "open_prs": None,
                    "live_claims": None,
                    "claims": [],
                    "verdict": "named-not-watched",
                }
            )
    problems = [
        s for s in streams
        if s["verdict"] in (
            "named-not-live", "live-not-named", "named-not-watched",
        )
    ]
    unknowns = [
        s for s in streams
        if s["verdict"] in ("named-unverified", "unverified")
    ]
    any_live = any(
        s["verdict"] in ("ok", "live-not-named") for s in streams
    )
    if problems:
        state = "mismatch"
    elif unknowns:
        state = "partial"
    elif not named_set and not any_live:
        state = "idle"
    else:
        state = "match"
    return {
        "state": state,
        "named": named_set,
        "streams": streams,
        "provenance": PROVENANCE.format(at=_iso(moment)),
    }


def section_for_packet(
    entries: list[tuple[str, str]],
    sections: list[dict],
    moment: datetime,
    claims_forms: dict[str, str] | None = None,
) -> dict:
    """The cross-check section for one packet build: the
    boards come from the packet's own per-repo sections (the
    open PR counts it already read) plus one claims read per
    repo, run here. A repo whose packet read failed carries
    its problem into the check — the check judges it unknown,
    never zero. A repo's declared claims form chooses the
    claims read (issue #1460)."""
    forms = claims_forms or {}
    boards: list[dict] = []
    for section in sections:
        repo = section["repo"]
        if section.get("read") != "ok":
            boards.append(
                {
                    "repo": repo,
                    "open_prs": None,
                    "live_claims": None,
                    "problem": section.get("problem", ""),
                }
            )
            continue
        claims, problem = _read_claims(
            repo, moment, forms.get(repo, "comment")
        )
        boards.append(
            {
                "repo": repo,
                "open_prs": section["prs"]["open_count"],
                "live_claims": claims,
                "problem": problem,
            }
        )
    return compute_section([name for name, _work in entries], boards, moment)


def section_lines(section: dict) -> list[str]:
    """The check's plain-words lines for the rendered
    report's Active Work area: the agreement stated when the
    block and the boards agree (the idle state stated as
    itself), and one line per stream the directions fail or
    the read could not judge — a mismatch is printed on the
    surface the report exists for, never carried silently."""
    state = section["state"]
    if state == "match":
        return [
            "Active Work check: the block and the boards agree "
            "— every named stream has live work, and every "
            "stream with live work is named."
        ]
    if state == "idle":
        return [
            "Active Work check: no stream is named and no live "
            "work stands on any watched board — the house reads "
            "idle, as recorded."
        ]
    lines: list[str] = []
    for stream in section["streams"]:
        verdict = stream["verdict"]
        name = stream["name"]
        if verdict == "named-not-live":
            lines.append(
                f"Active Work check: {name} is named in the "
                f"block, but no live work stands on its board "
                f"({stream['repo']}: 0 open PRs, 0 live claims) "
                "— the block names work the board does not show."
            )
        elif verdict == "live-not-named":
            lines.append(
                f"Active Work check: {name} has live work on "
                f"its board ({stream['repo']}: "
                f"{stream['open_prs']} open PR(s), "
                f"{stream['live_claims']} live claim(s)) but "
                "is not named in the block."
            )
        elif verdict == "named-not-watched":
            lines.append(
                f"Active Work check: {name} is named in the "
                "block, but no watched repo carries that name "
                "— the check cannot stand behind it."
            )
        elif verdict in ("named-unverified", "unverified"):
            problem = stream.get("problem", "")
            if verdict == "named-unverified":
                lines.append(
                    f"Active Work check: {name} is named in "
                    f"the block, but its board could not be "
                    f"read ({problem}), so the check cannot "
                    "say whether live work stands behind it."
                )
            else:
                lines.append(
                    f"Active Work check: {name}'s board could "
                    f"not be read ({problem}), so the check "
                    "cannot say whether it should be named."
                )
    if section["state"] == "mismatch":
        lines.append(
            "Active Work check: the block and the boards "
            "disagree — the lines above name where."
        )
    else:
        lines.append(
            "Active Work check: every direction that could be "
            "read agrees; the lines above name the boards that "
            "could not be read."
        )
    return lines


# ---------------------------------------------------------------------------
# the standalone run — the same inputs and boards, no packet,
# no watermark. The driver and the heartbeat gate on its exit.
# ---------------------------------------------------------------------------


def run_active_check(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. The inputs
    are validated exactly as the report validates them — a
    config problem, no checkpoint configured, a checkpoint
    that is not a file or cannot be read, a block absent,
    empty or malformed — and each refuses in plain words
    before any board is read. Nothing is written and no
    watermark moves: the watermark file is not even opened."""
    from .statusreport import _resolve, parse_active_work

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
                f"or name a pool in {statuspacket.CONFIG_REL}. "
                "A check over an empty pool would say nothing, "
                "so the check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None
    if not watch.checkpoint:
        return Found(
            lines=[
                "no checkpoint is configured for this watch: "
                "the check reads Active Work from the driver "
                "checkpoint's machine-lifted block, and no path "
                "is named. Declare checkpoint: in "
                "design/status.yaml (the requester's profile, "
                "or the top level). The check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-checkpoint"},
        ), None
    checkpoint_path = _resolve(root, watch.checkpoint)
    if not checkpoint_path.is_file():
        return Found(
            lines=[
                f"the configured checkpoint {checkpoint_path} "
                "is not a file. The check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "checkpoint-missing"},
        ), None
    try:
        checkpoint_text = checkpoint_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return Found(
            lines=[
                f"the configured checkpoint {checkpoint_path} "
                "cannot be read as UTF-8 text. The check did "
                "not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "checkpoint-missing"},
        ), None
    entries, problem = parse_active_work(checkpoint_text)
    if problem:
        return Found(
            lines=[problem.rstrip(".") + ". The check did not run."],
            status="FAIL",
            fields={"requester": watch.requester, "error": "bad-checkpoint"},
        ), None
    boards: list[dict] = []
    for repo in watch.repos:
        section, read_problem, _states = statuspacket._read_repo(repo, None)
        if read_problem:
            boards.append(
                {
                    "repo": repo,
                    "open_prs": None,
                    "live_claims": None,
                    "problem": read_problem,
                }
            )
            continue
        claims, claims_problem = _read_claims(
            repo, moment, watch.claims_form_for(repo)
        )
        boards.append(
            {
                "repo": repo,
                "open_prs": section["prs"]["open_count"],
                "live_claims": claims,
                "problem": claims_problem,
            }
        )
    section = compute_section(
        [name for name, _work in entries], boards, moment
    )
    lines = [
        f"active work check for requester {watch.requester!r} "
        f"({len(watch.repos)} repo(s), {len(entries)} named "
        "stream(s))",
    ]
    for stream in section["streams"]:
        if stream["verdict"] in ("ok", "quiet"):
            detail = (
                f"{stream['open_prs']} open PR(s), "
                f"{stream['live_claims']} live claim(s)"
            )
            named_words = "named" if stream["named"] else "not named"
            live_words = (
                "live work stands"
                if stream["verdict"] == "ok"
                else "no live work"
            )
            lines.append(
                f"{stream['repo']}: {named_words}, {live_words} "
                f"({detail}) — {stream['verdict']}."
            )
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] in ("match", "idle") else "FAIL"
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "named": len(section["named"]),
        "state": section["state"],
        "problems": sum(
            1
            for s in section["streams"]
            if s["verdict"] in (
                "named-not-live", "live-not-named", "named-not-watched",
            )
        ),
    }
    return Found(lines=lines, status=status, fields=fields), section


def active_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status active-check``."""
    down = github_stand_down(
        _root(ctx), "The active check",
        "the read of each repo's open issues and pull requests",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found, _section = run_active_check(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
