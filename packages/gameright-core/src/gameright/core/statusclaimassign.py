"""The claim command's assignment-form acts (issue
#1460): the claim and the release on a board whose
claims stand in the assignment field and the journal.

The form, in the Author's direction (2026-12-19): the
assignment field carries THAT an issue is held, never
who; the journal's claim events are the holder record,
and the claim act — the one component that knows the
agent's name at claim time — appends its event in the
act itself. No comment is posted and no label is
applied: the comment form's acts stand in
``statusclaimact`` / ``statusclaimrelease`` for the
boards that carry them, and a board's declared form
(``statuspacket``'s ``claims_form:``) chooses which
pair of acts runs.

Both acts here stand on the same discipline as the
comment form's: every refusal is plain words before
any write; the guards are the ledger's own read of the
issue (``statusclaims.issue_ledger_assignment``, judged
over the board's assignment and the journal's events);
and the act verifies by re-reading both halves — the
assignment on the board and the hold in the journal —
or names the half that does not stand, with its
remedy. The write order is the board first, the
journal second: an assignment edit that fails leaves
nothing anywhere, and a journal append that fails
after it leaves a standing assignment with no journal
hold — the ledger's unrecorded class, which a re-run
of the claim completes by appending the event.

The scan-bounded reading binds both acts: an
assignment standing with fresh board activity but no
journal hold inside the scan is a hold the machinery
cannot see whole, and neither act moves over it — the
claim refuses it as held, the release refuses it as
unjudgeable, each naming the bound.
"""
from __future__ import annotations

from . import statusclaimboard as board
from . import statusclaimjournal, statusclaims, statusrows
from . import statusclaimtext as text
from .found import Found
from .statusclaimact import Act, live_claims, scope_words
from .statuspacket import _iso

PROVENANCE = (
    "the act and its verification read the issue through "
    "`gh` at {at}: the issue's body, comments, labels, "
    "state and assignees from `gh issue view --json "
    "body,comments,labels,state,assignees`, the repo's "
    "open PRs from `gh pr list --state open --json "
    "number,title,body,createdAt,updatedAt`; the claim "
    "events are the journal leg's own read and append "
    "through the deployment's publish door (the windowed "
    "scan, its span stated in the act's lines); the "
    "assignment is set and cleared through `gh issue "
    "edit` in the same act; no comment is posted and no "
    "label is applied"
)


def _entry(
    act: Act, journal: statusclaimjournal.Journal
) -> tuple[dict | None, dict | None, str]:
    """(ledger entry, span, problem): the issue's entry
    in the assignment form, from a fresh board read and
    the journal leg's scan."""
    record, problem = board.read_issue(act.repo, act.issue)
    if record is None:
        return None, None, problem
    prs, problem = board.read_prs(act.repo)
    if prs is None:
        return None, None, problem
    try:
        events, span = journal.claim_events()
    except statusclaimjournal.JournalProblem as exc:
        return None, None, str(exc)
    comments = record.get("comments")
    if not isinstance(comments, list):
        comments = []
    own = [
        event
        for event in events
        if event["repo"] == act.repo and event["issue"] == act.issue
    ]
    entry = statusclaims.issue_ledger_assignment(
        act.issue,
        comments,
        record.get("assignees"),
        own,
        prs,
        act.moment,
    )
    act.fields["journal_span"] = (
        f"seq {span['from_seq']}–{span['latest']}"
    )
    return entry if entry is not None else _EMPTY, span, ""


_EMPTY: dict = {"issue": 0, "verdict": "none", "claims": [], "malformed": []}


def _blank(entry: dict | None) -> dict | None:
    """The entry the guards judge: an issue carrying no
    claims at all reads as the empty entry, not None."""
    if entry is None or entry is _EMPTY:
        return _EMPTY
    return entry


def _scan_bounded(entry: dict) -> bool:
    return any(
        claim["state"] == "scan-bounded" for claim in entry["claims"]
    )


def _unrecorded(entry: dict) -> bool:
    return any(
        claim["state"] == "unrecorded" for claim in entry["claims"]
    )


def run_act(
    act: Act,
    watch,
    batch: str,
    note: str,
    release: bool,
) -> Found:
    """One assignment-form act, claim or release: the
    journal leg opens first — an assignment-form act
    without its journal is an act the tool declines
    whole, before any write, since the journal is the
    holder record the form stands on."""
    try:
        journal = statusclaimjournal.open_journal(watch.claims_journal)
    except statusclaimjournal.JournalProblem as exc:
        return act.fail("journal-unreadable", str(exc) + ".")
    if journal is None:
        return act.fail(
            "no-journal",
            f"{act.repo}'s claims form is assignment, and "
            "no claims journal is declared "
            "(`claims_journal:` in design/status.yaml) — "
            "under this form the journal's claim events "
            "are the holder record, so the act declines "
            "whole rather than set an assignment whose "
            "holder nothing records. Declare the journal "
            "leg, or read the board under the comment form.",
        )
    entry, _span, problem = _entry(act, journal)
    if entry is None:
        return act.fail("unread-issue", problem)
    entry = _blank(entry)
    if release:
        return _run_release(act, journal, entry)
    return _run_claim(act, journal, entry, batch)


# -- the claim act ---------------------------------------------------


def _run_claim(
    act: Act,
    journal: statusclaimjournal.Journal,
    entry: dict,
    batch: str,
) -> Found:
    repo, issue, agent = act.repo, act.issue, act.agent
    live = live_claims(entry)
    own_live = [c for c in live if c["agent"] == agent]
    other_live = [c for c in live if c["agent"] != agent]
    if other_live:
        standing = next(
            (c for c in other_live if c["state"] == "standing"),
            other_live[0],
        )
        return act.fail(
            "held-by-another",
            f"{repo} #{issue} already stands under a "
            f"live claim — {standing['agent']} "
            f"({scope_words(standing)}, claimed "
            f"{standing['date']}) holds it, in the "
            "journal's claim events. The first claim "
            "wins (§3); this tool does not claim over "
            "a standing hold. Resolve the hold on the "
            "issue, or wait for it to lapse or be "
            "released.",
        )
    if _scan_bounded(entry):
        return act.fail(
            "held-scan-bounded",
            f"{repo} #{issue} stands assigned with fresh "
            "work in the lapse window, but no claim event "
            "for it stands inside the journal scan "
            f"({act.fields.get('journal_span', '')}) — a "
            "hold stands there that this read cannot see "
            "whole, and the tool does not claim over it. "
            "The holder releases, or the hold lapses, "
            "before a new claim is judged.",
        )
    if own_live:
        own = own_live[0]
        act._carry(own)
        act.lines.append(
            f"{agent} already holds {repo} #{issue} live "
            f"({scope_words(own)}, claimed {own['date']}) "
            "in the journal's claim events, and the "
            "assignment stands — no second event was "
            "appended; the act completes around the "
            "standing claim."
        )
        return _verify_claim(act, journal)
    # The Row derives from the issue's BODY record only:
    # the gate's source moved with this form (the
    # comment-carried records were migrated into bodies
    # in this build's landing, and none strands).
    record, problem = board.read_issue(repo, issue)
    if record is None:
        return act.fail("unread-issue", problem)
    derivation = statusrows.find_record(record.get("body"), [])
    if derivation is None:
        return act.fail(
            "no-row",
            "no derivation record stands on the issue's "
            "body — under the assignment form the claim "
            "gate reads the body only (comment-carried "
            "records were migrated into bodies when this "
            "form landed), so the triage derivation "
            "settles no Row for it, and this command "
            "accepts no free-typed Row. Record the row "
            "in the body first, then claim.",
        )
    doors = None
    door_note = ""
    if (
        derivation.get("kind") == "none"
        and str(derivation.get("reason") or "").startswith("door:")
    ):
        doors, door_note = text.declared_doors(repo)
    row_line, refusal = text.derive_row(
        derivation, batch, doors, door_note
    )
    if refusal:
        return act.fail("no-row", refusal)
    if derivation["kind"] == "row":
        row, batch_value, door = derivation["slug"], batch, ""
    else:
        row, batch_value, door = "", "", derivation["reason"][len("door:"):].strip()
    act.fields["row"] = row or "none"
    act.fields["batch"] = batch_value
    act.fields["door"] = door
    login = board.account_login()
    if not login:
        return act.fail(
            "no-account",
            "the run's `gh` account could not be read "
            "(`gh api user`), so the assignment's login "
            "cannot be named — nothing was written: no "
            "assignment stands and no claim event was "
            "appended.",
        )
    assigned = board.assignee_logins(record)
    if login not in assigned:
        if not board.edit_assignment(repo, issue, add=True, login=login):
            return act.fail(
                "assign-failed",
                f"setting the assignment on {repo} "
                f"#{issue} through `gh issue edit` "
                "failed — nothing else was attempted: "
                "no claim event was appended, so the "
                "act leaves no half behind it.",
            )
    try:
        answer = journal.append_claim(
            kind="claim.taken",
            repo=repo,
            issue=issue,
            agent=agent,
            row=row,
            batch=batch_value,
            door=door,
            moment=act.moment,
        )
    except statusclaimjournal.JournalProblem as exc:
        return act.fail(
            "half-act-journal",
            f"the assignment stands on {repo} #{issue}, "
            f"but its claim event could not be appended: "
            f"{exc}. The act is a half-act — the board "
            "shows the issue held and the journal names "
            "no holder (the ledger's unrecorded class). "
            "Re-running the claim completes the act: the "
            "standing assignment is read, and the event "
            "is appended.",
        )
    act.lines.append(
        f"claim taken on {repo} #{issue}: the assignment "
        f"is set (account {login}), and the journal's "
        f"claim event stands at seq {answer['seq']} "
        f"naming {agent} (Row: {row_line}, keyed from "
        "the issue's body derivation record, "
        f"Date: {act.moment.date().isoformat()}). No "
        "comment was posted and no label was applied."
    )
    return _verify_claim(act, journal)


def _verify_claim(
    act: Act, journal: statusclaimjournal.Journal
) -> Found:
    repo, issue, agent = act.repo, act.issue, act.agent
    entry, _span, problem = _entry(act, journal)
    if entry is None:
        return act.fail(
            "unverified",
            "the act's verification re-read failed: " + problem,
        )
    entry = _blank(entry)
    own = [
        c for c in live_claims(entry) if c["agent"] == agent
    ]
    if not own:
        return act.fail(
            "unverified",
            "the verification re-read does not show "
            f"{agent}'s claim standing live on "
            f"{repo} #{issue} — the assignment and the "
            "journal together do not show it, and the "
            "act does not claim a success its own "
            "readers cannot see.",
        )
    if own[0]["state"] == "colliding":
        return act.fail(
            "collision",
            f"the claim stands and the assignment is "
            f"set, but the re-read shows {repo} #{issue} "
            "in collision — another live claim arrived "
            "while the act ran. The collision is the "
            "gate's to name and the issue's to resolve; "
            "the first claim stands (§3).",
        )
    act.lines.append(
        f"verified by the ledger's re-read: {agent}'s "
        f"claim on {repo} #{issue} stands live "
        f"({scope_words(own[0])}, claimed "
        f"{own[0]['date']}), the assignment stands on "
        "the issue, and the journal's claim events are "
        "the only holder record."
    )
    act.lines.append(
        "provenance: "
        + PROVENANCE.format(at=_iso(act.moment))
        + "."
    )
    return Found(lines=act.lines, status="PASS", fields=act.fields)


# -- the release act -------------------------------------------------


def _run_release(
    act: Act,
    journal: statusclaimjournal.Journal,
    entry: dict,
) -> Found:
    repo, issue, agent = act.repo, act.issue, act.agent
    own = None
    for claim in entry["claims"]:
        if claim["agent"] == agent:
            own = claim
            break
    if own is None:
        holders = live_claims(entry)
        if holders:
            standing = holders[0]
            return act.fail(
                "not-the-holder",
                f"{agent} holds no claim on "
                f"{repo} #{issue} to release — the "
                f"standing claim is "
                f"{standing['agent']}'s "
                f"({scope_words(standing)}, claimed "
                f"{standing['date']}), in the journal's "
                "claim events. A release must name its "
                "own agent: one agent's release does not "
                "end another's hold.",
            )
        if _scan_bounded(entry):
            return act.fail(
                "held-scan-bounded",
                f"{repo} #{issue} stands assigned with "
                "fresh work in the lapse window, but no "
                "claim event for it stands inside the "
                f"journal scan "
                f"({act.fields.get('journal_span', '')}) "
                "— whose hold it is cannot be judged "
                "from this read, and the release does "
                "not act over a hold it cannot name.",
            )
        return act.fail(
            "no-claim",
            f"no claim by {agent} stands on "
            f"{repo} #{issue} — there is nothing for "
            "this release to end.",
        )
    act._carry(own)
    if own["state"] == "lapsed":
        return act.fail(
            "already-lapsed",
            f"{agent}'s claim on {repo} #{issue} "
            f"({scope_words(own)}, claimed "
            f"{own['date']}) has already lapsed — "
            f"its last activity stands at "
            f"{own['last_activity']}, past the "
            "protocol's 2-hour expiry, so the issue "
            "already stands back in the pool. There "
            "is nothing for a release to end.",
        )
    if own["state"] == "released":
        act.lines.append(
            f"{agent}'s claim on {repo} #{issue} "
            f"({scope_words(own)}, claimed "
            f"{own['date']}) already stands released "
            f"({own['released_at']}) in the journal — "
            "no second release was appended; the act "
            "completes around it."
        )
    else:
        try:
            answer = journal.append_claim(
                kind="claim.released",
                repo=repo,
                issue=issue,
                agent=agent,
                row=own["row"],
                batch=own["batch"],
                door=own["door"],
                moment=act.moment,
            )
        except statusclaimjournal.JournalProblem as exc:
            return act.fail(
                "half-act-journal",
                f"the release could not be appended to "
                f"the journal: {exc}. The claim still "
                "stands — the journal is the holder "
                "record, and a release it does not carry "
                "has not happened. Re-running the "
                "release completes the act.",
            )
        act.lines.append(
            f"release recorded on {repo} #{issue}: the "
            f"journal's claim event stands at seq "
            f"{answer['seq']} ending {agent}'s hold "
            f"({scope_words(own)}, claimed "
            f"{own['date']}), Date: "
            f"{act.moment.date().isoformat()}. No "
            "comment was posted and no label was touched."
        )
    return _verify_release(act, journal)


def _verify_release(
    act: Act, journal: statusclaimjournal.Journal
) -> Found:
    repo, issue, agent = act.repo, act.issue, act.agent
    entry, _span, problem = _entry(act, journal)
    if entry is None:
        return act.fail(
            "unverified",
            "the act's verification re-read failed: " + problem,
        )
    entry = _blank(entry)
    own = None
    for claim in entry["claims"]:
        if claim["agent"] == agent:
            own = claim
            break
    if own is None or own["state"] != "released":
        return act.fail(
            "unverified",
            "the verification re-read does not show "
            f"{agent}'s claim on {repo} #{issue} as "
            "released in the journal — the act does "
            "not claim a success its own reader "
            "cannot see.",
        )
    remaining = live_claims(entry)
    if remaining:
        holder = remaining[0]
        act.lines.append(
            f"verified by the ledger's re-read: the "
            f"release stands, and the assignment stays "
            f"on {repo} #{issue} — "
            f"{holder['agent']}'s live claim "
            f"({scope_words(holder)}, claimed "
            f"{holder['date']}) still holds the issue, "
            "and the field is the issue's, not one "
            "holder's."
        )
        act.lines.append(
            "provenance: "
            + PROVENANCE.format(at=_iso(act.moment))
            + "."
        )
        return Found(
            lines=act.lines, status="PASS", fields=act.fields
        )
    # No live claim remains: the assignment comes off,
    # where it stands.
    record, problem = board.read_issue(repo, issue)
    if record is None:
        return act.fail(
            "unverified",
            "the act's verification re-read failed: " + problem,
        )
    logins = board.assignee_logins(record)
    removed: list[str] = []
    for login in logins:
        if not board.edit_assignment(
            repo, issue, add=False, login=login
        ):
            return act.fail(
                "half-act-assignment",
                f"the release stands in the journal, "
                f"but clearing the assignment of "
                f"{login} on {repo} #{issue} through "
                "`gh issue edit` failed — the act is "
                "a half-act: the hold is ended and the "
                "board still shows the issue held. "
                "Re-running the release completes "
                "the act.",
            )
        removed.append(login)
    taken = (
        "the assignment is cleared"
        if removed
        else "no assignment stood"
    )
    act.lines.append(
        f"verified by the ledger's re-read: the "
        f"release stands, no live claim remains on "
        f"{repo} #{issue}, and {taken} — the issue "
        "stands back in the pool."
    )
    act.lines.append(
        "provenance: "
        + PROVENANCE.format(at=_iso(act.moment))
        + "."
    )
    return Found(
        lines=act.lines, status="PASS", fields=act.fields
    )
