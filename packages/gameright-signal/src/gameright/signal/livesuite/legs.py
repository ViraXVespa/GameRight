"""The live suite's legs. Each leg fires its channel
through the act that fires it in production — the serve's
signed publish route, the GitHub egress and its ingress
derivations, the relay's writer, the design routes, the
wiring arming act, the worktree queue's own commands —
and verifies the outcome where the outcome lives. A leg
writes nothing by hand that a sender would not write;
its reads are the assertion reads in `reads`.

A leg returns (ok, lines): the verdict in plain words
with the evidence it read. A leg that cannot fire
through a standing route fails in plain words — the
suite files it as a hole; it does not route around it.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from types import SimpleNamespace

from . import reads


class Leg:
    """One leg's account."""

    def __init__(self, name: str, channel: str):
        self.name = name
        self.channel = channel
        self.ok = False
        self.lines: list[str] = []

    def say(self, line: str) -> None:
        self.lines.append(line)

    def verdict(self, ok: bool, line: str) -> bool:
        self.ok = ok
        self.lines.append(line)
        return ok


def _emit(ctx, kind: str, worker: str, line: str, **kw):
    """One emission through the serve's signed publish
    route — the surface's egress driver, in the emit
    library's own form."""
    from ..emit.run import run_emit

    args = SimpleNamespace(
        kind=kind, worker=worker, line=line,
        issue=kw.get("issue", "GameRight#3028"), desk="GameRight",
        deployment=ctx.deployment, surface=None, serve_url=None,
        phase=kw.get("phase", ""), door="", label=kw.get("label", ""),
        assignment=kw.get("assignment", ""),
        assignment_routing=kw.get("assignment_routing", ""),
        course=kw.get("course", ""), parent=kw.get("parent", ""),
        role=kw.get("role", ""), routing=kw.get("routing", ""),
        agent_id="", proof=kw.get("proof", ""), species="",
        act_blocked="", tree="", clearance="", owner_word="",
        readonly=bool(kw.get("readonly", False)), private=False,
        file=None, started_at=0.0, finished_at=0.0,
        root="", flag={},
    )
    return run_emit(args)


def _emit_retry(ctx, kind: str, worker: str, line: str, **kw):
    """An emission with one re-fire on a refusal. The
    publish route's refusal states that nothing was
    written and names the re-fire as its own cure; one
    re-fire separates a dropped connection (the run of
    20270101-203755 lost two emissions to it) from a
    standing refusal, which fails the leg on the second
    refusal's evidence."""
    found = _emit(ctx, kind, worker, line, **kw)
    if found.status != "PASS":
        import time as _time

        _time.sleep(2.0)
        found = _emit(ctx, kind, worker, line, **kw)
    return found


def _refusal_tail(text: str, limit: int = 2000) -> str:
    """A refused act's output, carried at the length that
    names it: the tail, never a head truncation. A
    refusal's name stands at its end — a traceback's
    exception line is its last line — so a head cut at a
    few hundred characters files a repro that cannot
    name its own failure (GR #3161: the protocol leg's
    filed evidence ended mid-frame, the exception
    unrecoverable from the record). The tail keeps the
    naming end whole; the marker states the cut where
    one stands."""
    text = text.strip()
    if len(text) <= limit:
        return text
    return "[...head elided...]\n" + text[-limit:]


def _gh(ctx, *argv: str, check: bool = True) -> str:
    """The surface's GitHub egress: gh, as the surface's
    own act, in the checkout the run stands in."""
    done = subprocess.run(
        ["gh", *argv], capture_output=True, text=True,
        cwd=ctx.root or None, timeout=120,
    )
    if check and done.returncode != 0:
        raise RuntimeError(
            f"gh {' '.join(argv[:2])} refused: "
            f"{_refusal_tail(done.stderr)}")
    return done.stdout.strip()


def _cli(ctx, *argv: str) -> str:
    """A standing gameright command, run as the surface
    runs it (the run's own interpreter and tree)."""
    done = subprocess.run(
        [sys.executable, "-m", "gameright", *argv],
        capture_output=True, text=True, cwd=ctx.root or None,
        timeout=600, env={**os.environ},
    )
    if done.returncode != 0:
        raise RuntimeError(
            f"gameright {' '.join(argv[:3])} refused: "
            f"{_refusal_tail(done.stdout + done.stderr)}")
    return done.stdout.strip()


def leg_surface(ctx) -> Leg:
    """Leg 0 — the surface's own egress: the run's
    started emission, published through the signed route
    before the legs began, standing on the page."""
    leg = Leg("surface", "gameright_domain")
    row = reads.worker_standing(ctx.db, ctx.worker)
    if not row:
        return _fail(leg, f"the run's worker {ctx.worker} does not stand")
    leg.say(f"worker {ctx.worker} stands ({row[1]}) in standing_workers")
    state = reads.fetch_state(ctx.serve_url)
    if reads.state_carries(state, ctx.worker):
        leg.say("the worker stands in /state — the page carries the run")
    else:
        return _fail(leg, "the worker does not stand in /state")
    return _pass(leg, "the surface's signed publish route carried the"
                      " run's own opening onto the page")


def leg_domain(ctx) -> Leg:
    """Leg 1 — gameright_domain: a specimen worker's
    started and finished emissions, written by the
    serve's DomainWriter."""
    leg = Leg("domain", "gameright_domain")
    # The specimen carries the run's own id: a fixed name
    # lets a prior run's leftover standing satisfy this
    # run's reads (the run of 20270101-203755's
    # presentation leg read a crashed run's specimen).
    worker = f"suite3028-domain-{ctx.run_id}"
    ctx.domain_worker = worker
    ctx.specimens.append(worker)
    head = reads.notice_head(ctx.db, "public")
    found = _emit_retry(ctx, "started", worker,
                        "Live suite specimen: the domain channel's"
                        " worker", assignment="G")
    if found.status != "PASS":
        return _fail(leg, f"the started emission refused: {found.lines}")
    row = reads.wait_for(
        lambda: reads.worker_standing(ctx.db, worker), bound=60)
    if not row:
        return _fail(leg, "the specimen worker does not stand")
    leg.say(f"specimen {worker} stands ({row[1]}), assignment"
            f" {row[2] or 'unstated'}")
    notice = reads.wait_notice(ctx.db, "public", "gameright_domain",
                               head, match=worker, bound=120)
    if not notice:
        return _fail(leg, "no domain notice names the specimen's start")
    leg.say(f"domain notice {notice[0]} names the specimen's start")
    found = _emit_retry(ctx, "finished", worker,
                        "Live suite specimen: the domain channel"
                        " verified", proof="GameRight#3028")
    if found.status != "PASS":
        return _fail(leg, f"the finished emission refused: {found.lines}")
    def _finished():
        standing = reads.worker_standing(ctx.db, worker)
        return standing if standing and standing[1] == "finished" \
            else None

    row = reads.wait_for(_finished, bound=60)
    if not row:
        return _fail(leg, "the specimen's finish does not stand")
    notice = reads.wait_notice(ctx.db, "public", "gameright_domain",
                               int(notice[0]), match=worker, bound=120)
    if not notice:
        return _fail(leg, "no domain notice names the specimen's finish")
    leg.say(f"domain notice {notice[0]} names the specimen's finish")
    return _pass(leg, "the DomainWriter's started/finished pair fired"
                      " the domain channel and stands read back")


def open_specimen_issue(ctx) -> int:
    """The scenario's live issue, opened through the
    GitHub egress — the wake leg's ground and the
    claims leg's. Opened once, as scenario setup
    between the domain and claims legs; its number
    stands on the run. The card opens carrying
    nothing: its Priority field is the wake leg's own
    act, set through the fields' route once the card
    stands in the layer (GR #3187)."""
    if ctx.issue_number:
        return ctx.issue_number
    url = _gh(ctx, "issue", "create", "--repo", ctx.repo,
              "--title",
              f"Live suite specimen (run {ctx.run_id}): the signal"
              " chain exercised end to end",
              "--body",
              "Opened by the live NOTIFY suite (GR #3028) as its"
              " scenario's live issue: the wake and claims legs fire"
              " on this card through the board's own acts, and the"
              " cleanup leg closes it. Its closure is the suite's"
              " own doing, in the open.")
    ctx.issue_number = int(url.rstrip("/").rsplit("/", 1)[-1])
    return ctx.issue_number


_FIELD_DEFINITIONS_QUERY = (
    "query { user(login: \"%s\")"
    " { issueFields(first: 50) { nodes {"
    " ... on IssueFieldSingleSelect { id name"
    " options { id name } } } } } }")

#: The set's mutation. Its payload's value stands as
#: the IssueFieldValue union, on which the platform
#: refuses every direct selection whole — the return
#: selection rides the fragment on the single-select
#: value, the concrete type the fields stand as, and
#: the value's field (itself the IssueFields union)
#: fragments the same way (GR #3204).
_CREATE_FIELD_VALUE_MUTATION = (
    "mutation($issue: ID!, $field: ID!,"
    " $option: ID!) { createIssueFieldValue(input: {"
    " issueId: $issue, issueField: { fieldId: $field,"
    " singleSelectOptionId: $option } })"
    " { issueFieldValue {"
    " ... on IssueFieldSingleSelectValue { id name"
    " field { ... on IssueFieldSingleSelect { name }"
    " } } } } }")


def set_specimen_priority(ctx) -> None:
    """The specimen card's Priority field, set to
    high through the fields' proved route (GR
    #3186's GraphQL face, GR #3187): the field and
    its high option resolved at the asking from the
    account's field definitions, the value set once
    the card stands in the layer — the set after the
    standing is what lands the blocker-card entry,
    the crossing judged on the field's movement onto
    a card the record already holds."""
    import json

    number = open_specimen_issue(ctx)
    standing = reads.wait_for(
        lambda: reads.issue_standing(ctx.db, ctx.repo, number),
        bound=60)
    if not standing:
        raise RuntimeError(
            "the specimen issue does not stand in the layer")
    owner = ctx.repo.split("/", 1)[0]
    definitions = json.loads(_gh(
        ctx, "api", "graphql",
        "-H", "GraphQL-Features: issue_fields",
        "-f", "query=" + _FIELD_DEFINITIONS_QUERY % owner))
    field_id = option_id = None
    for node in ((definitions.get("data") or {}).get("user")
                 or {}).get("issueFields", {}).get("nodes") or []:
        if node.get("name") == "Priority":
            field_id = node.get("id")
            for option in node.get("options") or []:
                if option.get("name") == "high":
                    option_id = option.get("id")
    if not field_id or not option_id:
        raise RuntimeError(
            "the account's field definitions name no Priority"
            " field with a high option")
    node_id = _gh(ctx, "api",
                  f"repos/{ctx.repo}/issues/{number}",
                  "--jq", ".node_id")
    _gh(ctx, "api", "graphql",
        "-H", "GraphQL-Features: issue_fields",
        "-f", "query=" + _CREATE_FIELD_VALUE_MUTATION,
        "-F", f"issue={node_id}",
        "-F", f"field={field_id}",
        "-F", f"option={option_id}")


def leg_claims(ctx) -> Leg:
    """Leg 2 — gameright_claims: the /claim comment on
    the specimen issue, derived by the GitHub ingress
    and taken by the DomainWriter; the /release comment
    closes the leg's second half."""
    leg = Leg("claims", "gameright_claims")
    number = open_specimen_issue(ctx)
    head = reads.notice_head(ctx.db, "public")
    _gh(ctx, "issue", "comment", str(number), "--repo", ctx.repo,
        "--body", "/claim")
    notice = reads.wait_notice(
        ctx.db, "public", "gameright_claims", head,
        fields={"number": number, "action": "taken"},
        bound=ctx.bound)
    if not notice:
        return _fail(leg, "no claims notice names the specimen's take"
                          " — the /claim derivation did not land")
    leg.say(f"claims notice {notice[0]}: {notice[2]}")
    holder = reads.wait_for(
        lambda: reads.issue_claim(ctx.db, ctx.repo, number),
        bound=60)
    if not holder:
        return _fail(leg, "the claim does not stand in issue_claim")
    leg.say(f"the claim stands held by {holder}")
    ctx.claim_holder = holder
    _gh(ctx, "issue", "comment", str(number), "--repo", ctx.repo,
        "--body", "/release")
    notice = reads.wait_notice(
        ctx.db, "public", "gameright_claims", int(notice[0]),
        fields={"number": number, "action": "released"},
        bound=ctx.bound)
    if not notice:
        return _fail(leg, "no claims notice names the release")
    leg.say(f"claims notice {notice[0]}: {notice[2]}")
    cleared = reads.wait_for(
        lambda: True if reads.issue_claim(ctx.db, ctx.repo, number)
        is None else None, bound=60)
    if not cleared:
        return _fail(leg, "the claim still stands after the release")
    ctx.claim_holder = ""
    return _pass(leg, "the claim took and released through the board's"
                      " own acts, both firings in the record")


def leg_wake(ctx) -> Leg:
    """Leg 3 — gameright_wake: the specimen issue
    stood opened, and its Priority field set to high
    through the fields' route once the card stood in
    the layer; the DomainWriter's issue write recorded
    the field's standing and its blocker-card wake in
    the same transaction (GR #3187)."""
    leg = Leg("wake", "gameright_wake")
    number = open_specimen_issue(ctx)
    set_specimen_priority(ctx)
    rows = reads.wait_for(
        lambda: reads.wake_entries_for(ctx.db, ctx.repo, number,
                                       "blocker-card") or None,
        bound=ctx.bound)
    if not rows:
        return _fail(leg, "no blocker-card wake stands for the"
                          " specimen issue")
    leg.say(f"wake entry {rows[0][0]} stands: {rows[0][2]}")
    notice = reads.wait_notice(ctx.db, "public", "gameright_wake",
                               ctx.heads["public"], bound=30)
    if not notice:
        return _fail(leg, "no wake notice stands in the record for"
                          " the run's window")
    leg.say(f"wake notice {notice[0]} stands in the record")
    return _pass(leg, "the field-carrying card recorded its"
                      " wake and fired the wake channel")


def leg_relay(ctx) -> Leg:
    """Leg 4 — gameright_relay: an ask between two
    specimen workers through the relay's writer, answered
    by the target; the asker's own wait returns the
    answer. The channel's first recorded live firings."""
    leg = Leg("relay", "gameright_relay")
    from ..domainrelay import RelayWriter, wait_for_answer

    asker, target = "suite3028-relay-a", "suite3028-relay-b"
    for worker, line in (
        (asker, "Live suite specimen: the relay's asking worker"),
        (target, "Live suite specimen: the relay's answering worker"),
    ):
        found = _emit(ctx, "started", worker, line, assignment="C",
                      readonly=True)
        if found.status != "PASS":
            return _fail(leg, f"{worker}'s start refused: {found.lines}")
    ctx.specimens.extend([asker, target])
    head = reads.notice_head(ctx.db, "public")
    writer = RelayWriter(ctx.write_db)
    entry = writer.ask(
        asker, target,
        f"Live suite run {ctx.run_id}: state your standing in one"
        " line, for the relay leg's verification.")
    leg.say(f"relay entry {entry.id} stands open")
    notice = reads.wait_notice(ctx.db, "public", "gameright_relay",
                               head, bound=120)
    if not notice:
        return _fail(leg, "the ask fired no relay notice in the record")
    leg.say(f"relay notice {notice[0]} (the ask): {notice[2]}")
    answered = writer.answer(
        entry.id, target,
        "Standing by, mid-run — the relay leg's specimen answer.")
    leg.say(f"entry {answered.id} answered by {target}")
    notice = reads.wait_notice(ctx.db, "public", "gameright_relay",
                               int(notice[0]), bound=120)
    if not notice:
        return _fail(leg, "the answer fired no relay notice")
    leg.say(f"relay notice {notice[0]} (the answer): {notice[2]}")
    from ..domainrelay import RelayTimeout

    listen_db = ctx.fresh_connection()
    try:
        settled = wait_for_answer(listen_db, ctx.write_db, entry.id,
                                  asker, timeout=60)
    except RelayTimeout:
        return _fail(leg, "the asker's wait was cut at its bound"
                          " with the answer standing — the wake"
                          " did not reach the waiter")
    finally:
        listen_db.close()
    if not settled.answer:
        return _fail(leg, "the asker's wait returned no answer")
    leg.say(f"the asker's wait returned: {settled.answer}")
    return _pass(leg, "the relay's ask and answer fired their channel"
                      " and the wait woke on the answer's write")


def leg_presentation(ctx) -> Leg:
    """Leg 5 — gameright_presentation: the domain leg's
    write fired the presentation channel at commit (the
    workers table stands in the notified set); the
    page's prepared state carries the specimen."""
    leg = Leg("presentation", "gameright_presentation")
    notice = reads.wait_notice(ctx.db, "public", "gameright_presentation",
                               ctx.heads["public"], match="workers",
                               bound=60)
    if not notice:
        return _fail(leg, "no presentation notice names the workers"
                          " table in the run's window")
    leg.say(f"presentation notice {notice[0]} names the workers table")
    state = reads.fetch_state(ctx.serve_url)
    if not ctx.domain_worker:
        return _fail(leg, "the domain leg stood no specimen for"
                          " this run — the page's read has nothing"
                          " of this run's to carry")
    if not reads.state_carries(state, ctx.domain_worker):
        return _fail(leg, "/state does not carry the domain specimen")
    leg.say("/state carries the domain specimen — the page's prepared"
            " state refreshed on the notice")
    return _pass(leg, "the presentation channel fired on the write and"
                      " the page's read carries the specimen")


def _design_note(ctx, piece: str, body: str) -> str:
    return _cli(ctx, "doc", "design-note", "--piece", piece,
                "--kind", "note", "--body", body,
                "--source", "GameRight#3028",
                "--author", "GameRight desk (live suite)")


def leg_design(ctx) -> Leg:
    """Leg 6 — gameright_design: the run's statement on
    the suite's own design piece, through the
    design-note route."""
    leg = Leg("design", "gameright_design")
    piece = "design/signal-live-suite.md"
    row = ctx.db.execute(
        "SELECT id FROM design.pieces WHERE path = %s", (piece,)
    ).fetchone()
    if not row:
        return _fail(leg, f"the suite's design piece {piece} does not"
                          " stand — the build's crossing has not landed")
    piece_id = int(row[0])
    head = reads.notice_head(ctx.db, "design")
    out = _design_note(
        ctx, piece,
        f"Live suite run {ctx.run_id} exercised the design channel"
        " through this piece: the run's statement, standing as the"
        " suite's record on its own home.")
    leg.say(out.splitlines()[0] if out else "the note dispatched")
    notice = reads.wait_notice(ctx.db, "design", "gameright_design",
                               head, fields={"piece": piece_id},
                               bound=120)
    if not notice:
        return _fail(leg, "no design notice names the suite's piece")
    leg.say(f"design notice {notice[0]}: {notice[2]}")
    composed = ctx.db.execute(
        "SELECT id FROM standing_notices WHERE channel ="
        " 'gameright_design' AND id > %s", (0,)).fetchone()
    if composed:
        leg.say("the firing composes into standing_notices, the page's"
                " stream")
    return _pass(leg, "the design write fired its channel and stands"
                      " in the composed record")


def leg_protocol(ctx) -> Leg:
    """Leg 7 — gameright_protocol: the run's statement on
    the Gather unit's piece; the DocumentConsumer's fold
    lands the piece's section, and the section's landing
    fires the protocol channel — its first recorded live
    firing."""
    leg = Leg("protocol", "gameright_protocol")
    piece = "protocol/gather.md"
    row = ctx.db.execute(
        "SELECT id FROM design.pieces WHERE path = %s", (piece,)
    ).fetchone()
    if not row:
        return _fail(leg, f"the piece {piece} does not stand")
    piece_id = int(row[0])
    head = reads.notice_head(ctx.db, "design")
    out = _design_note(
        ctx, piece,
        f"Live suite run {ctx.run_id} gathered its census at the"
        " layer's faces and exercised the protocol channel through"
        " this unit's piece: the run's gather statement, standing"
        " as the suite's record of the exercise.")
    leg.say(out.splitlines()[0] if out else "the note dispatched")
    notice = reads.wait_notice(ctx.db, "design", "gameright_protocol",
                               head, fields={"piece": piece_id},
                               bound=ctx.fold_bound)
    if not notice:
        return _fail(leg, "the fold landed no protocol notice inside"
                          f" the leg's {ctx.fold_bound:.0f}s bound —"
                          " the section's landing did not fire the"
                          " channel in the window")
    leg.say(f"protocol notice {notice[0]}: {notice[2]}")
    return _pass(leg, "the fold's section landing fired the protocol"
                      " channel, keyed by the Gather unit")


def specimen_entry(run_id: str) -> tuple[str, str]:
    """The specimen PR's pooled changelog entry, in
    pr-submit's form: the versionless next-<slug>.md
    name and the completed entry text for one run. One
    definition for every route that opens or repairs a
    specimen — the wiring leg at its opening, and the
    supply act for a specimen that stands already."""
    rel = f"changelog/unreleased/next-live-suite-run-{run_id}.md"
    text = (
        "bump: patch\nship: no\nkind: changed\n\n"
        f"The live suite's run {run_id} (GR #3028) appends"
        " its record to the suite's run log — the wiring leg's"
        " specimen PR, carrying no product change.\n"
    )
    return rel, text


def supply_specimen_entry(tree, run_id: str) -> str:
    """The opening route's entry act: write the run's
    completed entry into a specimen tree, in place.
    Returns the entry's path relative to the tree."""
    rel, text = specimen_entry(run_id)
    path = tree / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return rel


def check_specimen_change(tree) -> str | None:
    """The changelog family's check over a specimen
    tree's committed change, in the form the seats run
    it — the gate the opening act must pass before any
    PR opens. None where the change stands; the check's
    own lines where it does not."""
    done = subprocess.run(
        [sys.executable, "-m", "gameright", "doc", "changelog",
         "check", "--range", "origin/main...HEAD",
         "--base-ref", "origin/main"],
        capture_output=True, text=True, cwd=str(tree),
        timeout=600, env={**os.environ},
    )
    if done.returncode == 0:
        return None
    return _refusal_tail(done.stdout + done.stderr)


def leg_wiring(ctx) -> Leg:
    """Leg 8 — the wiring relation (pr.settled): the
    run's record appended to the suite's run log and
    submitted as a real PR; the arming act (trigger-arm,
    the registration's own route) states the watch; the
    suite reads its own delivery after the PR settles
    under its armed auto-merge."""
    leg = Leg("wiring", "gameright_domain")
    trigger = f"pr-settling-suite3028-{ctx.run_id}"
    existing = reads.trigger_row(ctx.db, trigger)
    if existing and existing[2].get("fired"):
        rows = reads.deliveries_for(ctx.db, "pr.settled", ctx.run_id, 0)
        if rows:
            leg.say(f"the watch already fired: delivery {rows[0][0]}")
            return _pass(leg, "the pr.settled delivery stands from"
                              " the earlier attempt")
    import pathlib
    wt = pathlib.Path(ctx.scratch) / "wiring-wt"
    branch = f"suite/run-{ctx.run_id}"
    _git(ctx, "fetch", "origin", "main", "--quiet")
    _git(ctx, "worktree", "add", "-b", branch, str(wt), "origin/main")
    ctx.wiring_worktree = str(wt)
    log_rel = ("packages/gameright-signal/src/gameright/signal/"
               "livesuite/runs.md")
    log_path = wt / log_rel
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(f"\n- Run {ctx.run_id}: the wiring leg's record —"
                 " this PR is the run's specimen, its settling the"
                 " leg's outcome.\n")
    # The opening act supplies the specimen's changelog
    # entry itself, in pr-submit's form (GR #3035's
    # protocol, which covered seat submissions): a
    # completed next-<slug>.md committed by the opening
    # act, the family's check run over the change before
    # the PR opens. The route's first form opened without
    # it and the specimen settled red on the cheap gate
    # (PR #3117) — the gate doing its job, the opening
    # route the defect.
    entry_rel = supply_specimen_entry(wt, ctx.run_id)
    _git(ctx, "add", log_rel, entry_rel, worktree=wt)
    _git(ctx, "commit", "-m",
         f"Live suite run {ctx.run_id}: the wiring leg's record"
         " (GR #3028)", worktree=wt)
    checked = check_specimen_change(wt)
    if checked is not None:
        return _fail(leg, "the specimen change does not pass"
                          " the changelog family's check — no"
                          f" PR was opened: {checked}")
    leg.say("the specimen's entry stands supplied by the"
            " opening act and its change passes the family's"
            " check")
    _git(ctx, "push", "origin", branch, worktree=wt)
    pr_url = _gh(ctx, "pr", "create", "--repo", ctx.repo,
                 "--head", branch,
                 "--title", f"Live suite run {ctx.run_id}: the wiring"
                 " leg's record (GR #3028)",
                 "--body",
                 "The live NOTIFY suite's wiring-leg specimen: this"
                 " PR's settling, watched by the registration the run"
                 " arms on it, is the leg's outcome. Its change is"
                 " the run's record in the suite's run log.")
    number = int(pr_url.rstrip("/").rsplit("/", 1)[-1])
    ctx.wiring_pr = number
    leg.say(f"specimen PR #{number} stands open")
    out = _cli(ctx, "signal", "trigger-arm", "--name", trigger,
               "--panel", "pull_requests", "--repo", ctx.repo,
               "--number", str(number), "--field", "verdict_settled",
               "--equals", "true", "--desk", "GameRight",
               "--kind", "pr.settled",
               "--summary",
               f"suite3028 run {ctx.run_id} — PR #{number} has"
               " settled: the wiring leg's delivery.",
               "--deployment", ctx.deployment)
    leg.say("the watch stands armed: " + trigger)
    _gh(ctx, "pr", "merge", str(number), "--repo", ctx.repo, "--auto",
        "--merge")
    leg.say("auto-merge stands armed on the specimen PR")
    rows = reads.wait_for(
        lambda: reads.deliveries_for(ctx.db, "pr.settled", ctx.run_id,
                                     0) or None,
        bound=ctx.wiring_bound)
    if not rows:
        return _fail(leg, f"no pr.settled delivery stands for PR"
                          f" #{number} inside the leg's"
                          f" {ctx.wiring_bound:.0f}s bound — the PR"
                          " and its watch stand named for the scoped"
                          " re-run")
    leg.say(f"delivery {rows[0][0]}: {rows[0][3]}")
    row = reads.trigger_row(ctx.db, trigger)
    if row and row[2].get("fired"):
        leg.say("the trigger's fired stamp stands on its row")
    return _pass(leg, "the registration fired on the PR's settling"
                      " and the delivery stands read back")


def _git(ctx, *argv: str, worktree=None) -> str:
    # The run's root reads as its siblings read it
    # (_gh, _cli, the repro filing): an empty root is
    # the documented default — the current directory,
    # subprocess's None — never an empty cwd, which
    # subprocess raises as FileNotFoundError on the
    # empty string (GR #3196: the wiring leg's opening
    # acts are the suite's only no-worktree git calls,
    # so the leg died at its first act on any run whose
    # invocation carried no --root).
    done = subprocess.run(
        ["git", *argv], capture_output=True, text=True,
        cwd=str(worktree) if worktree else (ctx.root or None),
        timeout=300,
    )
    if done.returncode != 0:
        raise RuntimeError(
            f"git {argv[0]} refused: {done.stderr.strip()[:300]}")
    return done.stdout.strip()


def leg_queue(ctx) -> Leg:
    """Leg 9 — the queue: a specimen course under the
    gather-uip-document routing; its worker enters,
    exits at the phase boundary, and the queue's cycle
    preps the next phase under the uip role — the
    standing worker destroyed, the tree recreated cut to
    the new role's declared set. The worker's finish is
    recorded after the prep answers the boundary: the
    prep serves a standing job's next phase, and a
    finish standing first reads the row as the reap's
    ground (GR #3176)."""
    leg = Leg("queue", "gameright_domain")
    from ..worktreepool import cuts

    course = "3028-suite-queue"
    routing = "gather-uip-document"
    roles = reads.routing_roles(ctx.db, routing)
    if len(roles) < 2:
        return _fail(leg, f"the routing {routing} names fewer than"
                          " two roles in the standing declaration")
    first, second = roles[0], roles[1]
    units = reads.role_units(ctx.db)
    first_steps = "".join(sorted(units.get(first, []),
                                 key="DUCTAPERIG".index))
    second_steps = "".join(sorted(units.get(second, []),
                                  key="DUCTAPERIG".index))
    leg.say(f"the routing's phases: {first} ({first_steps}) then"
            f" {second} ({second_steps})")
    worker_a = "gr-3028-suite-queue"
    found = _emit(ctx, "started", worker_a,
                  "Live suite specimen: the queue leg's first phase",
                  assignment=first_steps, assignment_routing=routing,
                  course=course, routing=routing)
    if found.status != "PASS":
        return _fail(leg, f"the specimen's start refused:"
                          f" {found.lines}")
    row = reads.wait_for(lambda: reads.queue_row(ctx.db, course),
                         bound=120)
    if not row:
        return _fail(leg, "no taken queue row stands for the"
                          " specimen course")
    tree = row[2]
    leg.say(f"queue row {row[0]} taken, tree {tree}")
    ctx.queue_tree = tree
    _cli(ctx, "signal", "worktrees", "enter", "--repo", ctx.repo,
         "--course", course, "--deployment", ctx.deployment)
    _cli(ctx, "signal", "worktrees", "exit", "--repo", ctx.repo,
         "--course", course, "--deployment", ctx.deployment)
    leg.say("the worker entered and exited at the phase boundary")
    _cli(ctx, "signal", "worktrees", "cycle", "--repo", ctx.repo,
         "--deployment", ctx.deployment)
    row = reads.wait_for(
        lambda: (reads.queue_row(ctx.db, course)
                 if (reads.queue_row(ctx.db, course) or
                     (None,) * 4)[3] == second else None),
        bound=180)
    if not row:
        return _fail(leg, f"the queue row does not state the {second}"
                          " role after the cycle's prep")
    leg.say(f"queue row states role {row[3]}, job_phase {row[4]},"
            f" ready {row[5]}")
    declared = sorted(cuts.cut_set(tree, second))
    standing = sorted(cuts.cut_files(tree))
    if declared != standing:
        return _fail(leg, "the recreated tree's cut differs from the"
                          f" {second} role's declared set:"
                          f" declared {declared}, standing {standing}")
    leg.say(f"the recreated tree's cut equals the {second} role's"
            f" declared set ({len(standing)} files)")
    found = _emit_retry(ctx, "finished", worker_a,
                        "Live suite specimen: the first phase closes"
                        " at the boundary", proof="GameRight#3028")
    if found.status != "PASS":
        return _fail(leg, f"the boundary finish refused: {found.lines}")
    worker_b = "suite3028-queue-recreated"
    found = _emit(ctx, "started", worker_b,
                  "Live suite specimen: recreated under the new"
                  " configuration", assignment=second_steps,
                  parent=worker_a, readonly=True)
    if found.status != "PASS":
        return _fail(leg, f"the recreated worker's start refused:"
                          f" {found.lines}")
    ctx.specimens.append(worker_b)
    brow = reads.wait_for(
        lambda: reads.worker_standing(ctx.db, worker_b), bound=60)
    if not brow or brow[2] != second_steps:
        return _fail(leg, "the recreated worker's assignment notation"
                          f" does not read {second_steps}")
    leg.say(f"the recreated worker stands with assignment"
            f" {brow[2]} on its record")
    return _pass(leg, "the queue destroyed the standing worker and"
                      " recreated it under the new configuration,"
                      " the change readable on the row, the cut,"
                      " and the worker's face")


def leg_cleanup(ctx) -> Leg:
    """Leg 10 — cleanup: every specimen the run stood is
    finished by the run's end, and the closing account
    states the layer as it stood before the run, or
    names what it could not close."""
    leg = Leg("cleanup", "")
    open_items: list[str] = []
    if ctx.claim_holder:
        _gh(ctx, "issue", "comment", str(ctx.issue_number),
            "--repo", ctx.repo, "--body", "/release", check=False)
        open_items.append("the claim stood held at cleanup; a release"
                          " was posted in the cleanup act")
    for worker in ctx.specimens:
        row = reads.worker_standing(ctx.db, worker)
        if row and row[1] != "finished":
            found = _emit(ctx, "finished", worker,
                          "Live suite specimen: closed by the"
                          " cleanup leg", proof="GameRight#3028")
            if found.status != "PASS":
                open_items.append(f"{worker} would not finish:"
                                  f" {found.lines}")
    if ctx.issue_number:
        _gh(ctx, "issue", "close", str(ctx.issue_number),
            "--repo", ctx.repo, check=False)
        leg.say(f"specimen issue #{ctx.issue_number} closed")
    if ctx.queue_tree:
        out = _cli(ctx, "signal", "worktrees", "release",
                   "--repo", ctx.repo,
                   "--path", ctx.queue_tree,
                   "--deployment", ctx.deployment)
        leg.say("the specimen tree released")
    if ctx.wiring_worktree:
        try:
            _git(ctx, "worktree", "remove", "--force",
                 ctx.wiring_worktree)
            leg.say("the wiring leg's worktree removed")
        except RuntimeError:
            open_items.append("the wiring worktree stands at"
                              f" {ctx.wiring_worktree}")
    after = reads.conditions_digest(ctx.db)
    before = {tuple(r) for r in ctx.conditions_before}
    new_conditions = [r for r in after if tuple(r) not in before]
    for cond, key in new_conditions:
        leg.say(f"standing condition at close, not at open:"
                f" {cond} ({key})")
    for item in open_items:
        leg.say(item)
    if open_items:
        return _fail(leg, "cleanup named open items above")
    return _pass(leg, "every specimen finished, the layer stated as"
                      " it stood — no specimen standing, no suite"
                      " row open")


def _pass(leg: Leg, line: str) -> Leg:
    leg.verdict(True, line)
    return leg


def _fail(leg: Leg, line: str) -> Leg:
    leg.verdict(False, line)
    return leg
