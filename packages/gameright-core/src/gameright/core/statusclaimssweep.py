"""``gameright status claims-sweep`` and ``gameright
status claims-event``: the acting half of the claims
surface (issue #837).

The claims family shipped its reading half (the
ledger, ``statusclaims``) and its single-act half
(``status claim``, which posts one claim or release
block and its labels together, verified by re-read).
What stood missing is the board-side half
DepthDriver's local ``tools/claims.py`` placeholder
carries today: a handler and a sweep that react to
claim events — a claim posted, a claim gone stale, a
collision forming — and perform the board acts, so a
claim posted by hand, or left standing past its
window, is reconciled by machinery instead of by
whoever notices first. This module is that half, in
coupled form: two commands an adopter wires into its
own board automation (``setup ci`` generates the
workflow for a tree carrying the sweep's settings
file, ``.github/claims-sweep.yml``), judging every
act through the ledger itself — the same read the
shipped checks verify, so the sweep can never
disagree with the gate about what an issue needs.

**The sweep** (``claims-sweep``, the scheduled pass)
walks the repo's open issues, plus the claim labels'
standing sets in any state, and performs three acts:

- **label reconciliation** — the ``claimed`` label
  and its ``active`` companion (issue #1184) stand
  exactly where a live claim stands, as a pair:
  either applied where a live claim stands without
  it (a hand-posted claim's missing half), either
  removed where it stands with no live claim — a
  lapsed or released hold, an issue carrying no
  claim at all, and a closed issue still wearing
  one, the fossil the ledger cannot see because it
  reads open issues;
- **lapse naming** — a claim the ledger reads
  lapsed, on an issue no live claim holds, gets its
  pool return named on the issue: one comment per
  hold, naming the holder, the scope, the last
  activity, and the hold's referencing PRs as the
  continuation point. The label comes off in the
  same pass;
- **collision naming** — an issue the ledger reads
  in collision gets the collision named on the
  issue, both claimants named and the first claim
  standing (§3), once per formation. When a named
  collision no longer stands, the naming lifts
  silently — no comment answers it (issue #1369):
  the resolution is the ledger's own re-read (the
  release block, the standing claim), and a comment
  restating it is the echo the comment-traffic audit
  cut. A changed pair is a new formation and is
  named again.

**The event handler** (``claims-event``) is the
sweep's per-issue pass aimed by one event — the
placeholder's ``event`` mode, in this grammar. It
reads the event payload the runner hands it
(``GITHUB_EVENT_PATH`` / ``GITHUB_EVENT_NAME``) and
acts only on events that can change claim state: a
well-formed ``/claim`` block posted (the label pair
ensured, a collision the posting forms named in the
same handling), a well-formed ``/release`` block
posted (the pair reconciled), an issue closed (the
labels removed if either stands). Everything else
— a plain comment, a malformed block, a bot's
comment, a comment on a pull request, an unhandled
event — performs no act, and the run's outcome says
why. The evaluation an event reaches is the sweep's
own, so event and sweep never disagree.

**State and the activity doctrine.** State lives on
the board: the labels, and small hidden markers
inside the sweep's own comments
(``gr-claims-sweep:`` — the mark the claims readers
define at ``statusactive.SWEEP_MARK``). Only the
sweep's own (bot) comments count as its state: a
quoted marker in a person's comment is prose, not
state, and a label standing without the ledger's
live claim under it is reconciled whoever applied
it — the labels are a cache of the ledger's read,
and the cache is the sweep's to correct. The marked
comments themselves stand outside the ledger's
activity computation (the readers say why: a lapse
note counted as activity would revive the hold it
names), so a repeat pass over an unchanged board
changes nothing, and a ``--dry-run`` pass changes
nothing at all.

**Settings and modes.** ``.github/claims-sweep.yml``
is the opt-in, as ``.github/pr-sweep.yml`` is the PR
sweep's: a flat ``key: value`` file whose honoured
keys are ``label`` (default ``claimed``, the
protocol's label the claim act creates and applies)
and ``active_label`` (default ``active``, the
protocol's companion label the claim act creates
and applies beside it, issue #1184);
a tree without the file sweeps under the defaults,
and a malformed file is a plain-words refusal — the
sweep judges nothing under settings it cannot read.
A repo whose claims mode is ``off`` (#680) is named
off and nothing is swept there: the mode governs the
house's tooling, and the sweep is tooling. The
commands read and act through the GitHub API with
the run's token (``GITHUB_TOKEN``, else
``GH_TOKEN``); the repo is ``--repo`` or
``GITHUB_REPOSITORY``.

**The assignment form (issue #1460).** On a board
whose declared claims form is ``assignment``, the
sweep reconciles the assignment field against the
journal's claim events instead: the assignment stands
exactly where a live journal hold stands (set where a
window-standing hold lacks it, cleared where no live
hold stands — the lapse and release residue, the
unrecorded hand-set assignment, the closed issue's
fossil), the retired ``claimed``/``active`` pair comes
off wherever it stands, and no comment is ever posted
— lapse and collision naming retire on that form, and
the ledger's lines are the record. The event handler
reacts to ``assigned`` / ``unassigned`` / ``closed``
issue events and reads no comment grammar. A sweep
whose journal cannot be read refuses by name before
any act: it never reconciles blind.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status claims-sweep`` and ``status claims-event``
are **writes** — they post comments and reconcile
labels on the repo they sweep.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import statusactive, statusclaimboard, statusclaimjournal
from . import statusclaims, statuspacket
from .found import github_stand_down, read_only_stand_down
from .statusclaimact import live_claims, scope_words

CONFIG_REL = ".github/claims-sweep.yml"
TIME_FMT = "%Y-%m-%dT%H:%M:%SZ"
MARK = statusactive.SWEEP_MARK
DEFAULTS = {
    "label": statusclaimboard.CLAIM_LABEL,
    "active_label": statusclaimboard.ACTIVE_LABEL,
}


# ---------- settings ----------

def parse_config(text: str) -> dict:
    """The config is flat: `key: value`. Comments start with #."""
    cfg = dict(DEFAULTS)
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, _, val = line.partition(":")
        key, val = key.strip(), val.strip()
        if key not in DEFAULTS:
            continue
        cfg[key] = val.strip("'\"")
    if not cfg["label"]:
        raise ValueError("claims-sweep.yml: label must not be empty")
    if not cfg["active_label"]:
        raise ValueError(
            "claims-sweep.yml: active_label must not be empty"
        )
    return cfg


def load_config(root: Path) -> dict:
    path = root / CONFIG_REL
    return (
        parse_config(path.read_text(encoding="utf-8"))
        if path.is_file()
        else dict(DEFAULTS)
    )


# ---------- the sweep's own state, read from its comments ----------

def marker(kind: str, **fields: str) -> str:
    body = "".join(f" {k}={v}" for k, v in fields.items())
    return f"<!-- {MARK}:{kind}{body} -->"


def is_bot(user: dict | None) -> bool:
    user = user or {}
    return user.get("type") == "Bot" or str(user.get("login", "")).endswith("[bot]")


def _sweep_comments(comments: list[dict]) -> list[tuple[str, dict]]:
    """The sweep's own act records on one issue, in
    order: (kind, fields) per marked comment. Only
    the sweep's own (bot) comments count — a quoted
    marker in a person's comment is prose, not state."""
    out: list[tuple[str, dict]] = []
    for c in comments:
        if not is_bot(c.get("user")):
            continue
        found = statusactive.sweep_marker(c.get("body"))
        if found is not None:
            out.append(found)
    return out


def _named_lapses(comments: list[dict]) -> set[str]:
    """The holds (by their `since`) whose lapse this
    sweep has already named on the issue."""
    return {
        fields["since"]
        for kind, fields in _sweep_comments(comments)
        if kind == "lapsed" and fields.get("since")
    }


def _formations(comments: list[dict]) -> set[tuple[str, str]]:
    """The collision formations named on the issue:
    (standing hold's since, colliding hold's since)
    per naming. The lift is silent (issue #1369), so
    no lift state stands to read; `collisionlift`
    markers from before the cut still read as a
    naming of their pair — the pair was named, and
    nothing acts on it either way once it stops
    standing."""
    out: set[tuple[str, str]] = set()
    for kind, fields in _sweep_comments(comments):
        pair = (fields.get("first", ""), fields.get("second", ""))
        if kind in ("collision", "collisionlift") and all(pair):
            out.add(pair)
    return out


# ---------- the sweep logic (talks to GitHub only through the client, so tests can fake it) ----------

class ClaimsSweep:
    def __init__(
        self,
        gh,
        cfg: dict,
        now: datetime | None = None,
        *,
        form: str = "comment",
        journal=None,
        repo: str = "",
    ):
        self.gh, self.cfg = gh, cfg
        self.now = now or datetime.now(timezone.utc)
        self.label = cfg["label"]
        self.active_label = cfg["active_label"]
        self._board_labels: list[str] | None = None
        # The board's declared claims form (issue #1460):
        # on an assignment-form board the sweep reconciles
        # the assignment field against the journal's claim
        # events, removes the retired label pair wherever
        # they stand, and posts no comments at all — the
        # ledger's lines are the record there. The journal
        # reader is the statusclaimjournal seam (an object
        # with claim_events()); a sweep on an assignment
        # board without one never runs — _prepare refuses
        # it by name before any pass.
        self.form = form
        self.journal = journal
        self.repo = repo or getattr(gh, "repo", "")
        self._journal_events: list[dict] | None = None
        self._account_login: str | None = None

    # -- the assignment form's reads

    def _events(self) -> list[dict]:
        """The journal leg's claim events, read once per
        pass and shared by every issue in it."""
        if self._journal_events is None:
            if self.journal is None:
                raise statusclaimjournal.JournalProblem(
                    "the claims journal is not configured for "
                    "this sweep, so an assignment-form board "
                    "cannot be reconciled — the sweep never "
                    "reconciles blind (issue #1460)"
                )
            events, _span = self.journal.claim_events()
            self._journal_events = events
        return self._journal_events

    def _entry_for(self, record: dict, prs: list[dict]) -> dict | None:
        """The ledger's entry for one issue, in the
        board's declared form."""
        number = record["number"]
        comments = record.get("comments")
        if not isinstance(comments, list):
            comments = []
        if self.form == "assignment":
            own = [
                event
                for event in self._events()
                if event["repo"] == self.repo
                and event["issue"] == number
            ]
            return statusclaims.issue_ledger_assignment(
                number,
                comments,
                record.get("assignees"),
                own,
                prs,
                self.now,
            )
        return statusclaims.issue_ledger(number, comments, prs, self.now)

    def _login(self) -> str | None:
        if self._account_login is None:
            login = self.gh.account_login()
            self._account_login = login or ""
        return self._account_login or None

    # -- the labels' board half

    def _ensure_board_label(
        self, dry_run: bool, label: str | None = None
    ) -> str:
        """Ensure the board carries a claim label
        before it is applied anywhere (the claim label
        by default, its active companion when named);
        "" when it stands, else the reason it could
        not be made to stand. The board's labels are
        read once per pass."""
        label = label or self.label
        if self._board_labels is None:
            self._board_labels = self.gh.board_labels()
            if self._board_labels is None:
                return (
                    "the board's labels could not be read, "
                    f"so the {label} label could not be ensured"
                )
        if label in self._board_labels:
            return ""
        if dry_run:
            return ""
        if not self.gh.create_label(label):
            return f"creating the {label} label on the board failed"
        self._board_labels.append(label)
        return ""

    # -- the act texts

    def _lapse_text(self, number: int, claim: dict) -> str:
        prs = claim["prs"]
        if prs:
            links = ", ".join(f"#{n}" for n in prs)
            handoff = (
                f"\n\n**Work so far:** {links} — the open pull "
                f"request(s) referencing this issue under the "
                f"claim. The next claimant continues from there "
                f"instead of starting over."
            )
        else:
            handoff = (
                "\n\nNo open pull request references this issue "
                "under the claim, so there is nothing to "
                "continue from yet."
            )
        return (
            f"{marker('lapsed', since=claim['since'])}\n"
            f"**Claim lapsed (claims sweep).** {claim['agent']}'s "
            f"claim on this issue ({scope_words(claim)}, claimed "
            f"{claim['date']}) has lapsed — no progress note and "
            f"no referencing pull request within the protocol's "
            f"48 hours of its last activity "
            f"({claim['last_activity']}). The issue stands back "
            f"in the pool, and the `{self.label}` and "
            f"`{self.active_label}` labels come "
            f"off. Claiming it again takes a fresh `/claim` "
            f"block (or `gameright status claim`)."
            f"{handoff}"
        )

    def _collision_text(self, standing: dict, colliding: dict) -> str:
        return (
            f"{marker('collision', first=standing['since'], second=colliding['since'])}\n"
            f"**Collision (claims sweep).** This issue stands "
            f"under two live claims: {standing['agent']} "
            f"({scope_words(standing)}, claimed "
            f"{standing['date']}) holds it, and "
            f"{colliding['agent']} ({scope_words(colliding)}, "
            f"claimed {colliding['date']}) claims it live too. "
            f"The first claim stands (§3) — the later claim "
            f"does not displace it. Resolve the collision on "
            f"this issue: the later claimant releases, or the "
            f"holders coordinate here."
        )

    # -- one issue's pass

    def evaluate_issue(self, record: dict, entry: dict | None,
                       dry_run: bool = False) -> str:
        """The sweep's acts on one open issue, judged
        by the ledger's own entry for it. Returns the
        outcome words: the acts performed, joined with
        `+`, or `held` when a live claim stands and
        nothing needed doing, or `clean`."""
        number = record["number"]
        comments = record.get("comments")
        if not isinstance(comments, list):
            comments = []
        labels = record.get("labels") or []
        has_label = self.label in labels
        live = live_claims(entry)
        acts: list[str] = []

        # Collision naming, read against the formations
        # the sweep has already named. A named formation
        # that no longer stands lifts silently (issue
        # #1369): no comment, no act word — the ledger's
        # re-read already states the resolution, and a
        # comment restating it is the echo the
        # comment-traffic audit cut.
        named = _formations(comments)
        if entry and entry["verdict"] == "collision":
            standing = next(
                c for c in entry["claims"] if c["state"] == "standing"
            )
            for claim in entry["claims"]:
                if claim["state"] != "colliding":
                    continue
                pair = (standing["since"], claim["since"])
                if pair in named:
                    acts.append("already-named")
                else:
                    if not dry_run:
                        self.gh.comment(
                            number, self._collision_text(standing, claim)
                        )
                    acts.append("collision-named")

        # Lapse naming: the issue's current state is a
        # lapse (no live claim stands) and the hold has
        # not been named. A lapsed hold under a live
        # successor is history the ledger flags in its
        # section; the sweep leaves it unnamed here.
        if entry and entry["verdict"] == "lapsed":
            already = _named_lapses(comments)
            for claim in entry["claims"]:
                if claim["state"] != "lapsed":
                    continue
                if claim["since"] in already:
                    acts.append("already-named")
                    continue
                if not dry_run:
                    self.gh.comment(number, self._lapse_text(number, claim))
                acts.append("lapsed-named")

        # Label reconciliation: the labels are the
        # ledger's cache, and the cache follows the
        # read — the claim label and its active
        # companion stand as a pair, exactly where a
        # live claim stands.
        has_active = self.active_label in labels
        if live:
            if not has_label:
                problem = self._ensure_board_label(dry_run)
                if problem:
                    acts.append("label-failed")
                else:
                    if not dry_run:
                        self.gh.add_label(number, self.label)
                    acts.append("labelled")
            if not has_active:
                problem = self._ensure_board_label(
                    dry_run, self.active_label
                )
                if problem:
                    acts.append("active-label-failed")
                else:
                    if not dry_run:
                        self.gh.add_label(number, self.active_label)
                    acts.append("active-labelled")
        elif has_label or has_active:
            if entry is None:
                reason = "no claim"
            elif entry["verdict"] == "lapsed":
                reason = "lapsed"
            elif entry["verdict"] == "released":
                reason = "released"
            else:
                reason = "no claim"
            if has_label:
                if not dry_run:
                    self.gh.remove_label(number, self.label)
                acts.append(f"label-removed ({reason})")
            if has_active:
                if not dry_run:
                    self.gh.remove_label(number, self.active_label)
                acts.append(f"active-label-removed ({reason})")

        if acts:
            return "+".join(acts)
        return "held" if live else "clean"

    # -- the assignment form's acts (issue #1460)

    def evaluate_issue_assignment(
        self, record: dict, entry: dict | None, dry_run: bool = False
    ) -> str:
        """The sweep's acts on one open issue of an
        assignment-form board, judged by the assignment
        ledger's entry: the assignment stands exactly
        where a live journal hold stands, the retired
        label pair comes off wherever it stands, and no
        comment is ever posted — lapse and collision
        naming retire on this form; the ledger's lines
        are the record. A scan-bounded entry is never
        acted over: its hold stands beyond the scan, so
        the assignment stays as it stands."""
        number = record["number"]
        labels = record.get("labels") or []
        assignees = statusclaimboard.assignee_logins(record)
        live = live_claims(entry)
        acts: list[str] = []
        if self.label in labels:
            if not dry_run:
                self.gh.remove_label(number, self.label)
            acts.append("label-removed (retired form)")
        if self.active_label in labels:
            if not dry_run:
                self.gh.remove_label(number, self.active_label)
            acts.append("active-label-removed (retired form)")
        scan_bounded = bool(entry) and any(
            claim["state"] == "scan-bounded"
            for claim in entry["claims"]
        )
        if scan_bounded:
            acts.append("scan-bounded")
            return "+".join(acts)
        # A journal hold whose window still stands but
        # whose assignment fell reads lapsed in the fold
        # (standing requires the field) — it is not dead,
        # it is missing its board half, and setting the
        # assignment is the reconciliation that completes
        # it. A hold whose window has closed is dead
        # either way and never revives.
        assignable = False
        if not live and not assignees and entry:
            for claim in entry["claims"]:
                if claim["state"] != "lapsed":
                    continue
                if claim.get("released_at"):
                    continue
                last = statuspacket._parse_ts(claim["last_activity"])
                if last is not None and self.now - last <= statusactive.LAPSE:
                    assignable = True
                    break
        if live or assignable:
            if not assignees:
                login = self._login()
                if login is None:
                    acts.append("assignment-failed")
                else:
                    if not dry_run:
                        self.gh.assign(number, login)
                    acts.append("assigned")
        elif assignees:
            if entry is None:
                reason = "no claim"
            elif entry.get("assignment_fossil"):
                reason = "fossil"
            elif entry["verdict"] == "lapsed":
                reason = "lapsed"
            elif entry["verdict"] == "released":
                reason = "released"
            elif any(
                claim["state"] == "unrecorded"
                for claim in entry["claims"]
            ):
                reason = "unrecorded"
            else:
                reason = "no live claim"
            if not dry_run:
                for login in assignees:
                    self.gh.unassign(number, login)
            acts.append(f"assignment-cleared ({reason})")
        if acts:
            return "+".join(acts)
        return "held" if live else "clean"

    def evaluate_closed(self, record: dict, dry_run: bool = False) -> str:
        """The closed-issue act: the labels come off a
        closed issue still wearing either — the fossils
        the ledger cannot see, since it reads open
        issues. On an assignment-form board the
        assignment comes off too: a closed issue's hold
        is over, whoever the journal names."""
        labels = record.get("labels") or []
        acts: list[str] = []
        if self.label in labels:
            if not dry_run:
                self.gh.remove_label(record["number"], self.label)
            acts.append("closed-label-removed")
        if self.active_label in labels:
            if not dry_run:
                self.gh.remove_label(
                    record["number"], self.active_label
                )
            acts.append("closed-active-label-removed")
        if self.form == "assignment":
            assignees = statusclaimboard.assignee_logins(record)
            if assignees:
                if not dry_run:
                    for login in assignees:
                        self.gh.unassign(record["number"], login)
                acts.append("closed-assignment-cleared")
        return "+".join(acts) if acts else "nothing"

    # -- the passes

    def sweep(self, dry_run: bool = False) -> list[tuple[int, str]]:
        prs = self.gh.open_prs()
        if self.form == "assignment":
            # The journal leg reads once for the whole
            # pass; a journal that cannot answer refuses
            # the pass before any act (never blind).
            self._events()
        results: list[tuple[int, str]] = []
        seen: set[int] = set()
        for record in self.gh.open_issues():
            number = record["number"]
            entry = self._entry_for(record, prs)
            labels = record.get("labels") or []
            assigned = bool(
                statusclaimboard.assignee_logins(record)
            )
            if entry is None and not (
                self.label in labels
                or self.active_label in labels
                or assigned
            ):
                continue
            seen.add(number)
            if self.form == "assignment":
                outcome = self.evaluate_issue_assignment(
                    record, entry, dry_run
                )
            else:
                outcome = self.evaluate_issue(record, entry, dry_run)
            results.append((number, outcome))
        for label in (self.label, self.active_label):
            self._walk_labelled(label, prs, seen, results, dry_run)
        if self.form == "assignment":
            self._walk_assigned(prs, seen, results, dry_run)
        results.sort(key=lambda pair: pair[0])
        return results

    def _walk_assigned(
        self,
        prs: list[dict],
        seen: set[int],
        results: list[tuple[int, str]],
        dry_run: bool,
    ) -> None:
        """The assignment's standing set, in any state:
        the issues the other passes did not reach — a
        closed issue still carrying an assignment, the
        fossil the open-issue pass cannot see. A client
        that cannot list the set leaves the walk undone;
        the event handler still covers closes as they
        happen."""
        walker = getattr(self.gh, "assigned_issues", None)
        if walker is None:
            return
        for record in walker():
            number = record["number"]
            if number in seen:
                continue
            seen.add(number)
            if record.get("state") != "open":
                results.append(
                    (number, self.evaluate_closed(record, dry_run))
                )
            else:
                entry = self._entry_for(record, prs)
                results.append(
                    (
                        number,
                        self.evaluate_issue_assignment(
                            record, entry, dry_run
                        ),
                    )
                )

    def _walk_labelled(
        self,
        label: str,
        prs: list[dict],
        seen: set[int],
        results: list[tuple[int, str]],
        dry_run: bool,
    ) -> None:
        """One label's standing set, in any state: the
        issues the main pass did not reach — a closed
        issue still wearing the label, or an open one
        its read raced."""
        for record in self.gh.labelled_issues(label):
            number = record["number"]
            if number in seen:
                continue
            seen.add(number)
            if record.get("state") != "open":
                results.append(
                    (number, self.evaluate_closed(record, dry_run))
                )
            else:
                # An open labelled issue the main pass
                # did not reach (its read raced the
                # label's): judge it by the same pass.
                entry = self._entry_for(record, prs)
                if self.form == "assignment":
                    outcome = self.evaluate_issue_assignment(
                        record, entry, dry_run
                    )
                else:
                    outcome = self.evaluate_issue(record, entry, dry_run)
                results.append((number, outcome))

    def handle_event(self, event_name: str, event: dict) -> tuple[int | None, str]:
        """One event's handling: (issue number, outcome
        words). Only events that can change claim state
        reach an evaluation; the rest are ignored with
        their reason, without a board read."""
        issue = event.get("issue") or {}
        number = issue.get("number")
        if not number:
            return None, "ignored"
        if self.form == "assignment":
            # An assignment-form board's claim state
            # changes with its assignment and its close
            # (issue #1460): comment grammar is not read
            # there at all, and no comment is posted.
            if event_name != "issues" or event.get("action") not in (
                "assigned", "unassigned", "closed",
            ):
                return number, "ignored"
            if "pull_request" in issue:
                return number, "ignored (pull request)"
            record = self.gh.issue(number)
            if record is None:
                return number, "unread"
            if event.get("action") == "closed":
                return number, self.evaluate_closed(record)
            prs = self.gh.open_prs()
            entry = self._entry_for(record, prs)
            outcome = self.evaluate_issue_assignment(record, entry)
            return number, (
                "no-act" if outcome in ("held", "clean") else outcome
            )
        if event_name == "issues":
            if event.get("action") == "closed" and "pull_request" not in issue:
                record = self.gh.issue(number)
                if record is None:
                    return number, "unread"
                return number, self.evaluate_closed(record)
            return number, "ignored"
        if event_name != "issue_comment" or event.get("action") != "created":
            return None, "ignored"
        comment = event.get("comment") or {}
        if is_bot(comment.get("user")):
            return number, "ignored (bot)"
        if "pull_request" in issue:
            return number, "ignored (pull request)"
        body = comment.get("body") or ""
        claim = statusclaims.parse_claim_record(body)
        release = (
            None if claim is not None
            else statusclaims.parse_release_record(body)
        )
        if claim is None and release is None:
            return number, "ignored"
        parsed = claim if claim is not None else release
        if "malformed" in parsed:
            return number, "ignored (malformed)"
        record = self.gh.issue(number)
        if record is None:
            return number, "unread"
        if str(record.get("state", "")).upper() != "OPEN":
            return number, "ignored (closed)"
        prs = self.gh.open_prs()
        comments = record.get("comments")
        if not isinstance(comments, list):
            comments = []
        entry = statusclaims.issue_ledger(number, comments, prs, self.now)
        outcome = self.evaluate_issue(record, entry)
        return number, ("no-act" if outcome in ("held", "clean") else outcome)


# ---------- the real GitHub client ----------

class Gh:
    """The REST client, in the PR sweep's form: the
    run's token against the API, every read normalized
    to the shapes the ledger and the sweep judge —
    comments carry `body`, `createdAt` and `user`, as
    `gh`'s reads hand them to the ledger."""

    def __init__(self, repo: str, token: str, api: str = "https://api.github.com"):
        self.repo, self.token, self.api = repo, token, api.rstrip("/")

    def _req(self, method: str, path: str, body: dict | None = None, params: dict | None = None):
        url = f"{self.api}{path}" + (("?" + urllib.parse.urlencode(params)) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json", "User-Agent": "gameright-claims-sweep"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                return (json.loads(raw) if raw else None), resp.headers
        except urllib.error.HTTPError as exc:
            if method == "DELETE" and exc.code == 404:
                return None, {}
            raise RuntimeError(f"GitHub {method} {path} failed: HTTP {exc.code} {exc.read().decode()[:300]}") from exc

    def _pages(self, path: str, params: dict | None = None) -> list:
        out, page = [], 1
        while True:
            chunk, _ = self._req("GET", path, params={**(params or {}), "per_page": 100, "page": page})
            out += chunk
            if len(chunk) < 100:
                return out
            page += 1

    @staticmethod
    def _comment(c: dict) -> dict:
        return {"id": c["id"], "user": c["user"], "body": c.get("body") or "",
                "createdAt": c["created_at"]}

    @staticmethod
    def _issue(d: dict, comments: list[dict]) -> dict:
        return {"number": d["number"], "state": d["state"],
                "labels": [l["name"] for l in d["labels"]],
                "assignees": [
                    {"login": u["login"]}
                    for u in d.get("assignees") or []
                    if isinstance(u, dict) and u.get("login")
                ],
                "comments": comments}

    def _comments(self, n: int) -> list[dict]:
        return [self._comment(c) for c in self._pages(f"/repos/{self.repo}/issues/{n}/comments")]

    def open_issues(self) -> list[dict]:
        return [self._issue(d, self._comments(d["number"]))
                for d in self._pages(f"/repos/{self.repo}/issues", {"state": "open"})
                if "pull_request" not in d]

    def labelled_issues(self, label: str) -> list[dict]:
        return [self._issue(d, []) for d in
                self._pages(f"/repos/{self.repo}/issues", {"labels": label, "state": "all"})
                if "pull_request" not in d]

    def issue(self, n: int) -> dict | None:
        try:
            d, _ = self._req("GET", f"/repos/{self.repo}/issues/{n}")
        except RuntimeError:
            return None
        if not isinstance(d, dict) or "pull_request" in d:
            return None
        return self._issue(d, self._comments(n))

    def open_prs(self) -> list[dict]:
        return [{"number": p["number"], "title": p.get("title") or "",
                 "body": p.get("body") or "", "createdAt": p["created_at"],
                 "updatedAt": p["updated_at"]}
                for p in self._pages(f"/repos/{self.repo}/pulls", {"state": "open"})]

    def assigned_issues(self) -> list[dict]:
        return [self._issue(d, []) for d in
                self._pages(f"/repos/{self.repo}/issues", {"state": "all"})
                if "pull_request" not in d and d.get("assignees")]

    def account_login(self) -> str | None:
        try:
            d, _ = self._req("GET", "/user")
        except RuntimeError:
            return None
        if isinstance(d, dict) and d.get("login"):
            return str(d["login"])
        return None

    def assign(self, n: int, login: str) -> None:
        self._req(
            "POST", f"/repos/{self.repo}/issues/{n}/assignees",
            {"assignees": [login]},
        )

    def unassign(self, n: int, login: str) -> None:
        self._req(
            "DELETE", f"/repos/{self.repo}/issues/{n}/assignees",
            {"assignees": [login]},
        )

    def comment(self, n: int, body: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/comments", {"body": body})

    def add_label(self, n: int, label: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/labels", {"labels": [label]})

    def remove_label(self, n: int, label: str) -> None:
        self._req("DELETE", f"/repos/{self.repo}/issues/{n}/labels/{urllib.parse.quote(label)}")

    def board_labels(self) -> list[str] | None:
        try:
            return [l["name"] for l in self._pages(f"/repos/{self.repo}/labels")]
        except RuntimeError:
            return None

    def create_label(self, label: str) -> bool:
        description, color = statusclaimboard.LABEL_SPECS.get(
            label,
            (
                statusclaimboard.LABEL_DESCRIPTION,
                statusclaimboard.LABEL_COLOR,
            ),
        )
        try:
            self._req("POST", f"/repos/{self.repo}/labels", {
                "name": label,
                "description": description,
                "color": color,
            })
        except RuntimeError:
            return False
        return True


# ---------- the command handlers ----------

def _event_dry_run() -> bool:
    """The generated workflow's dry-run input, read from the
    event payload the runner hands the command — the PR
    sweep's proven route for the dispatch input."""
    path = os.environ.get("GITHUB_EVENT_PATH") or ""
    if not path:
        return False
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return (event.get("inputs") or {}).get("dry_run") == "true"


def _prepare(ctx, what: str, disables: str, acting: bool = True):
    """The two handlers' shared ground: (refusal, cfg,
    repo, gh, form, journal) — exactly one of the pair
    stands. Every
    refusal is plain words before any act: unreadable
    settings, no repo, no token, a broken status
    config, an off board. The tree's posture gates first
    (issue #944): under a non-GitHub source-control
    posture the surface stands down by name, and under
    the read-only posture an acting run stands down by
    name — the read (dry-run) form still prepares."""
    root_raw = str(getattr(ctx.args, "root", "") or "")
    root = Path(root_raw).expanduser() if root_raw else Path.cwd()
    for gate in (
        github_stand_down(root, what, disables),
        read_only_stand_down(root, what, "its acts on the board")
        if acting else None,
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            state = (
                "refused" if gate.fields.get("posture_problem")
                else "stood-down"
            )
            return (
                (gate.status, {"state": state, **gate.fields}),
                None, None, None, None, None,
            )
    try:
        cfg = load_config(root)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        ctx.out.line(f"Claims sweep refused: the settings at {root / CONFIG_REL} cannot be read ({exc}). Nothing was swept.")
        return (("FAIL", {"state": "refused", "error": "bad-config"}), None, None, None, None, None)
    repo = str(getattr(ctx.args, "repo", "") or "").strip() or os.environ.get("GITHUB_REPOSITORY", "")
    if not repo or "/" not in repo:
        ctx.out.line(
            "Claims sweep refused: no repo is named — pass --repo OWNER/REPO "
            "or run where GITHUB_REPOSITORY names it. Nothing was swept."
        )
        return (("FAIL", {"state": "refused", "error": "no-repo"}), None, None, None, None, None)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token:
        ctx.out.line(
            "Claims sweep refused: no GitHub token stands in the environment "
            "(GITHUB_TOKEN, else GH_TOKEN) — the sweep reads and acts "
            "through the GitHub API. Nothing was swept."
        )
        return (("FAIL", {"state": "refused", "error": "no-token"}), None, None, None, None, None)
    config, problems = statuspacket.load_config(root)
    if problems:
        ctx.out.line(
            "Claims sweep refused: the status config cannot be read ("
            + "; ".join(problems) + "). Nothing was swept."
        )
        return (("FAIL", {"state": "refused", "error": "bad-status-config"}), None, None, None, None, None)
    watch = statuspacket.resolve_watch(config, statuspacket.DEFAULT_REQUESTER, [repo], "", "")
    if watch.claims_mode_for(repo) == "off":
        ctx.out.line(
            f"Claims check: {repo}'s claims mode is off in the status "
            "config, so the claims sweep does not act there — it stands "
            "named off here, and nothing was swept."
        )
        return (("PASS", {"state": "off", "repo": repo}), None, None, None, None, None)
    form = watch.claims_form_for(repo)
    journal = None
    if form == "assignment":
        # An assignment-form board is reconciled against
        # the journal's claim events or not at all: a
        # journal that cannot open refuses the run by
        # name before any act — the sweep never
        # reconciles blind (issue #1460).
        try:
            journal = statusclaimjournal.open_journal(watch.claims_journal)
        except statusclaimjournal.JournalProblem as exc:
            ctx.out.line(
                f"Claims sweep refused: the claims journal cannot run ({exc}). "
                "Nothing was swept."
            )
            return (("FAIL", {"state": "refused", "error": "journal-unreadable"}), None, None, None, None, None)
        if journal is None:
            ctx.out.line(
                "Claims sweep refused: "
                f"{repo}'s claims form is assignment, and no claims journal "
                "is declared (`claims_journal:` in design/status.yaml) — "
                "the journal's claim events are the holder record the sweep "
                "reconciles against, so nothing was swept."
            )
            return (("FAIL", {"state": "refused", "error": "no-journal"}), None, None, None, None, None)
    gh = Gh(repo, token, os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    return (None, cfg, repo, gh, form, journal)


def _summary(lines: list[str], repo: str, mode: str) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY") or ""
    if not summary_path:
        return
    try:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(f"## Claims {mode} ({repo})\n\n")
            handle.write("\n".join(lines) + "\n")
    except OSError:
        pass


def claims_sweep(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status claims-sweep``:
    walk the repo's claim-carrying issues once, act and
    report per issue, and print the pass's record. The
    sweep's own failures refuse in plain words; the
    acts are the report, never the command's failure."""
    dry_run = bool(getattr(ctx.args, "dry_run", False)) or _event_dry_run()
    refusal, cfg, repo, gh, form, journal = _prepare(
        ctx, "The claims sweep",
        "the sweep of the repo's claim-carrying issues",
        acting=not dry_run,
    )
    if refusal is not None:
        return refusal
    try:
        results = ClaimsSweep(
            gh, cfg, form=form, journal=journal, repo=repo
        ).sweep(dry_run=dry_run)
    except statusclaimjournal.JournalProblem as exc:
        ctx.out.line(f"Claims sweep failed: {exc}")
        return "FAIL", {"state": "failed", "error": "journal-unreadable"}
    except RuntimeError as exc:
        ctx.out.line(f"Claims sweep failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    counts: dict[str, int] = {}
    acted: list[str] = []
    for number, what in results:
        ctx.out.line(f"#{number}: {what}")
        for part in what.split("+"):
            counts[part] = counts.get(part, 0) + 1
        if what not in ("clean", "held", "already-named"):
            acted.append(f"- #{number}: {what}")
    mode = " (dry run: nothing was changed)" if dry_run else ""
    ctx.out.line(
        f"Claims sweep over {repo}: {len(results)} claim-carrying "
        f"issue(s); {len(acted)} acted on{mode}."
    )
    _summary(
        [f"{len(results)} claim-carrying issue(s); {len(acted)} acted on{mode}."]
        + ([""] + acted if acted else []),
        repo, "sweep",
    )
    return "PASS", {
        "state": "swept",
        "repo": repo,
        "issues": len(results),
        "acted": len(acted),
        "dry_run": dry_run,
    }


def claims_event(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status claims-event``:
    handle the one event the runner hands the command.
    Without an event payload there is nothing to
    handle, and the run refuses in plain words."""
    refusal, cfg, repo, gh, form, journal = _prepare(
        ctx, "The claims event",
        "the handling of the runner's event",
        acting=not _event_dry_run(),
    )
    if refusal is not None:
        return refusal
    path = os.environ.get("GITHUB_EVENT_PATH") or ""
    event_name = os.environ.get("GITHUB_EVENT_NAME") or ""
    if not path or not event_name:
        ctx.out.line(
            "Claims event refused: no event stands in the environment "
            "(GITHUB_EVENT_PATH and GITHUB_EVENT_NAME name it) — the "
            "handler runs on a runner's event, and there is nothing "
            "to handle without one."
        )
        return "FAIL", {"state": "refused", "error": "no-event"}
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        ctx.out.line(f"Claims event refused: the event payload cannot be read ({exc}). Nothing was handled.")
        return "FAIL", {"state": "refused", "error": "bad-event"}
    try:
        number, outcome = ClaimsSweep(
            gh, cfg, form=form, journal=journal, repo=repo
        ).handle_event(event_name, event)
    except statusclaimjournal.JournalProblem as exc:
        ctx.out.line(f"Claims event failed: {exc}")
        return "FAIL", {"state": "failed", "error": "journal-unreadable"}
    except RuntimeError as exc:
        ctx.out.line(f"Claims event failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    where = f"#{number}" if number else "the event"
    ctx.out.line(f"Claims event ({event_name}) on {repo}: {where}: {outcome}.")
    _summary([f"{where}: {outcome}."], repo, "event")
    return "PASS", {
        "state": "handled",
        "repo": repo,
        "issue": number or 0,
        "outcome": outcome,
    }
