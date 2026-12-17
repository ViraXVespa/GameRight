"""``gameright status pr-sweep``: the scheduled
PR-verification sweep (issue #838).

The sweep is the in-repo, Actions-native successor to
DepthDriver's local ``tools/pr_sweep.py`` — one of the
ten placeholders the homebrew census (2026-12-16)
denominated: the function is harness-domain, so it
ships here in coupled form, the command plus the
generated workflow that runs it (``setup ci`` emits
``.github/workflows/gameright-pr-sweep.yml`` for a tree
that carries the sweep's settings file,
``.github/pr-sweep.yml``). The design is the
placeholder's, carried over whole — its two legs and
its cure axis are proven behaviour, and this module
changes the carrier, not the judgement:

- PRIMARY — a non-draft head standing at zero check
  runs past the grace window cannot verify itself,
  whatever the cause: a suppression directive in a
  head commit's message suppresses every workflow run
  for the push, and the suppressed pull request still
  reads MERGEABLE/CLEAN while nothing verified it
  (the hazard is DepthDriver issue #2133). Zero runs
  past grace blocks regardless of cause.
- SECONDARY — the head commit's message carries a
  CI-suppression directive. The scan matches
  structurally: the directive forms are assembled at
  runtime from fragments, so the literal directive
  appears nowhere in this module, its tests, or any
  tree that carries the guard. This leg names why
  the runs are absent when the message is the cause.
- THE CURE AXIS (DepthDriver issue #2213) — head
  movement, read beside the block: a non-draft pull
  request that is conflicted (or at zero check runs
  past the same grace, or judged settled-red under
  the union verdict) AND whose head commit is older
  than the cure window is named cure-ready — a
  comment puts the head's last movement time on its
  face and the cure label marks the branch for a cure
  worker. The sweep denominates and dispatches
  nothing itself; dispatching the cure is the desks'
  act. The naming lifts when the head moves or the
  stall otherwise clears. The settled-red trigger is
  issue #1009's denomination: a red head in motion is
  the merge gate's business, but a red head standing
  unmoved past the cure window is a stall — the merge
  gate is passive and speaks only at a merge attempt,
  so a standing red nobody is disposing was no one's
  chartered speech until the cure axis named it.

A finding posts a named block comment on the PR and
applies the block label, which merge discipline
treats as a hard stop. The block is lifted only when
a later head's check runs judge settled and green.
State lives on the PR itself: the labels and small
hidden markers inside the sweep's own comments, so
nothing else needs storing, and a repeat pass over
an unchanged head changes nothing. Only the sweep's
own (bot) comments count as state: a quoted marker
in a person's comment is prose, not state, and a
label standing without the sweep's comment under it
is a person's act, never the sweep's to lift. The
doctrine is the watcher's own (issue #654):
reconcile where the machinery can — the lifts are
the reconciliation — and flag only valid issues: a
head still inside its grace, a draft, a run merely
in flight, none of these is a finding.

The verification read is the union verdict, the same
judge ``status pr-verify`` derives from (issue
#865): the sweep fetches the head's whole check-run
read — every run, never the endpoint's
latest-per-name collapse, which would hide a set-
aside run before the judge could see it — and judges
it per check suite, a settled failure dominating a
disagreeing green. Zero runs is zero judged runs,
and a contested head is never read as green: beside
a standing block it holds the block — a failure is a
flag, an unsettled judged run a wait — and the block
lifts only on the settled-green verdict. A red head
with no block standing is no finding of the sweep's
*block*: red is the merge gate's business, and the
block names only what cannot verify itself. The cure
axis reads the same red head differently (issue
#1009): unmoved past the cure window, it is a stall,
and the cure naming — no block, no merge stop — puts
the standing failures on its face for a cure worker.

The sweep runs on a schedule and on manual dispatch —
triggers no commit message can suppress — and reads
the open pull requests through the GitHub API with
the run's token (``GITHUB_TOKEN``, else ``GH_TOKEN``);
the repo is ``--repo`` or ``GITHUB_REPOSITORY``. It
never checks out or runs code from a pull request.
Its settings stand in the tree it runs in:
``.github/pr-sweep.yml`` under ``--root`` (default:
the working directory's tree), a flat ``key: value``
file; a tree without the file sweeps under the
defaults the placeholder proved. A malformed settings
file is a plain-words refusal — the sweep judges
nothing under settings it cannot read.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status pr-sweep`` is a **write** — it posts comments
and applies labels to the repo it sweeps.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .found import github_stand_down, read_only_stand_down
from .statusprjudge import check_facts
from .statusprverdict import merge_verdict

CONFIG_REL = ".github/pr-sweep.yml"
TIME_FMT = "%Y-%m-%dT%H:%M:%SZ"
MARK = "gr-pr-sweep"
DEFAULTS = {
    "label": "ci-suppressed",
    "grace_minutes": 10,
    "cure_label": "cure-ready",
    "stale_minutes": 30,
}
MARKER = re.compile(r"<!--\s*" + MARK + r":(\w+)((?:\s+\w+=\S+)*)\s*-->")

# ---------- small helpers ----------

def parse_time(text: str) -> datetime:
    return datetime.strptime(text.replace("+00:00", "Z"), TIME_FMT).replace(
        tzinfo=timezone.utc
    )


def fmt_time(when: datetime) -> str:
    return when.astimezone(timezone.utc).strftime(TIME_FMT)


def age_words(age: timedelta) -> str:
    minutes = int(age.total_seconds() // 60)
    if minutes >= 120:
        return f"about {minutes // 60} hours"
    if minutes >= 60:
        return "about an hour"
    return f"{minutes} minutes"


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
        if isinstance(DEFAULTS[key], int):
            cfg[key] = int(val)
        else:
            cfg[key] = val.strip("'\"")
    if not cfg["label"]:
        raise ValueError("pr-sweep.yml: label must not be empty")
    if not cfg["cure_label"]:
        raise ValueError("pr-sweep.yml: cure_label must not be empty")
    if cfg["grace_minutes"] < 0:
        raise ValueError("pr-sweep.yml: grace_minutes must be 0 or more")
    if cfg["stale_minutes"] < 0:
        raise ValueError("pr-sweep.yml: stale_minutes must be 0 or more")
    return cfg


def load_config(root: Path) -> dict:
    path = root / CONFIG_REL
    return (
        parse_config(path.read_text(encoding="utf-8"))
        if path.is_file()
        else dict(DEFAULTS)
    )


def marker(kind: str, **fields: str) -> str:
    body = "".join(f" {k}={v}" for k, v in fields.items())
    return f"<!-- {MARK}:{kind}{body} -->"


def read_marker(body: str) -> tuple[str, dict] | None:
    m = MARKER.search(body or "")
    if not m:
        return None
    return m.group(1), dict(pair.split("=", 1) for pair in m.group(2).split())


def is_bot(user: dict | None) -> bool:
    user = user or {}
    return user.get("type") == "Bot" or str(user.get("login", "")).endswith("[bot]")


# ---------- the directive scan (structural: fragments, never the literal) ----------

def _join(*parts: str) -> str:
    return "".join(parts)


def directive_forms() -> tuple[list[str], str]:
    """The suppression directives GitHub honours in a commit message,
    assembled from fragments so the literal strings appear nowhere in
    this tree. Returns the bracketed forms and the trailer prefix;
    matching is case-insensitive."""
    verb = _join("sk", "ip")
    acts = _join("act", "ions")
    ci = _join("c", "i")
    neg = _join("n", "o")
    bracketed = [f"[{a} {b}]" for a, b in
                 ((verb, ci), (ci, verb), (neg, ci), (verb, acts), (acts, verb))]
    trailer = verb + _join("-", "checks", ":")
    return bracketed, trailer


def carries_directive(message: str) -> bool:
    """True when the message carries a suppression directive, in any of
    its bracketed forms or as a checks trailer set to true."""
    text = (message or "").lower()
    bracketed, trailer = directive_forms()
    if any(form in text for form in bracketed):
        return True
    return re.search(re.escape(trailer) + r"\s*true\b", text) is not None


# ---------- the sweep logic (talks to GitHub only through the client, so tests can fake it) ----------

class PrSweep:
    def __init__(self, gh, cfg: dict, now: datetime | None = None):
        self.gh, self.cfg = gh, cfg
        self.now = now or datetime.now(timezone.utc)
        self.label = cfg["label"]
        self.grace = timedelta(minutes=cfg["grace_minutes"])
        self.cure_label = cfg.get("cure_label", DEFAULTS["cure_label"])
        self.stale = timedelta(minutes=cfg.get("stale_minutes", DEFAULTS["stale_minutes"]))

    # -- the standing block, read back from the sweep's own comments
    def _block_state(self, comments: list[dict]) -> tuple[str | None, bool]:
        """(head of the latest block, whether a lift already answered it).
        Only the sweep's own (bot) comments count: a quoted marker in a
        person's comment is prose, not state."""
        blocked_head, lifted = None, False
        for c in comments:
            kind = read_marker(c["body"])
            if not kind or not is_bot(c.get("user")):
                continue
            if kind[0] == "block":
                blocked_head, lifted = kind[1].get("head"), False
            elif kind[0] == "lift":
                lifted = True
        return blocked_head, lifted

    def _block_text(self, pr: dict, age: timedelta,
                    directive: bool, zero_past_grace: bool) -> str:
        head = pr["head_sha"]
        reasons = []
        if zero_past_grace:
            reasons.append(
                f"- Its head commit (`{head[:7]}`) stands at **zero check runs**, "
                f"{age_words(age)} after the head's last activity — CI has had its "
                f"grace window ({self.cfg['grace_minutes']} minutes) and produced "
                f"nothing. Merging from this state lands the change unverified "
                f"while the pull request reads as clean.")
        if directive:
            reasons.append(
                "- Its head commit's message carries a **CI-suppression directive** "
                "(referred to by description, never quoted), so CI "
                "was switched off by the message itself.")
        return (f"{marker('block', head=head)}\n"
                f"**Blocked by the PR sweep: this pull request cannot verify itself.**\n\n"
                + "\n".join(reasons) +
                f"\n\nThe `{self.label}` label is a hard stop for merging. Push a head "
                f"whose message carries no suppression directive and whose check "
                f"runs judge settled and green, and the sweep lifts this block on "
                f"its next pass — a head whose check suites disagree is judged on "
                f"the failure standing among them, so a green run beside a failure "
                f"does not lift it. The design is "
                f"DepthDriver's PR sweeper (its issue #2133); this guard is "
                f"GameRight issue #838.")

    def _lift_text(self, pr: dict) -> str:
        head = pr["head_sha"]
        return (f"{marker('lift', head=head)}\n"
                f"**Block lifted by the PR sweep.** The head (`{head[:7]}`) now "
                f"reads settled and green over its check runs, so the "
                f"`{self.label}` label comes off.")

    # -- the cure naming, read back from the sweep's own comments
    def _cure_state(self, comments: list[dict]) -> tuple[str | None, bool]:
        """(head of the latest cure naming, whether a lift answered it).
        Only the sweep's own (bot) comments count, as for the block."""
        cured_head, lifted = None, False
        for c in comments:
            kind = read_marker(c["body"])
            if not kind or not is_bot(c.get("user")):
                continue
            if kind[0] == "cure":
                cured_head, lifted = kind[1].get("head"), False
            elif kind[0] == "curelift":
                lifted = True
        return cured_head, lifted

    def _cure_text(self, pr: dict, moved: datetime, idle: timedelta,
                   conflicted: bool, zero_past_grace: bool,
                   standing_red: bool = False,
                   failing: list[str] | None = None) -> str:
        head = pr["head_sha"]
        reasons = []
        if conflicted:
            reasons.append(
                "- It stands **in conflict with its base** (mergeable state: "
                "dirty), so no CI can start on it at all.")
        if zero_past_grace:
            reasons.append(
                f"- Its head stands at **zero check runs** past the grace "
                f"window ({self.cfg['grace_minutes']} minutes), so nothing is "
                f"verifying it.")
        if standing_red:
            names = ", ".join(f"`{name}`" for name in (failing or []))
            reasons.append(
                f"- Its head's settled check runs stand **red** "
                f"(failing: {names}), and the head has not moved since — "
                f"red in motion is the merge gate's business, but a red "
                f"head standing unmoved past the cure window is a stall "
                f"nobody is disposing (issue #1009).")
        return (f"{marker('cure', head=head, moved=fmt_time(moved))}\n"
                f"**Cure-ready (PR sweep): this branch has stopped moving "
                f"and cannot land itself.**\n\n"
                f"- Its head commit (`{head[:7]}`) is dated "
                f"**{fmt_time(moved)}** — {age_words(idle)} ago. The head has "
                f"not moved within the cure window "
                f"({self.cfg['stale_minutes']} minutes); comments and other "
                f"activity on the pull request are not branch movement.\n"
                + "\n".join(reasons) +
                f"\n\nThe `{self.cure_label}` label names this branch for a "
                f"cure worker under the standing claim machinery — the owner's "
                f"activity does not hold it. The sweep denominates and "
                f"dispatches nothing itself; dispatching the cure is the "
                f"desks' act. Push a head that clears the stall and the "
                f"sweep lifts this naming on its next pass. The design is "
                f"DepthDriver's PR sweeper (its issue #2213); the sweep's "
                f"block is GameRight issue #838's guard.")

    def _cure_lift_text(self, pr: dict) -> str:
        head = pr["head_sha"]
        return (f"{marker('curelift', head=head)}\n"
                f"**Cure-ready lifted by the PR sweep.** The head "
                f"(`{head[:7]}`) has moved or the stall has otherwise "
                f"cleared, so the `{self.cure_label}` label comes off.")

    def _checks_state(self, head: str) -> tuple[str, list[str]]:
        """The head's check state under the union
        verdict (issue #865): the whole check-run read
        judged by pr-verify's own judge — ``empty``,
        ``unsettled``, ``red`` or ``green`` — with the
        verdict's failing names beside it, for the cure
        naming to carry. A read the judge refuses is
        the sweep's failure, never a PR's verdict: the
        sweep judges nothing under a read it cannot
        parse. A read whose runs the projection could
        not attribute to this head (issue #898) reads
        ``partial`` where nothing stood judged — never
        ``empty``, so no cure is named over a read the
        judge could not account for."""
        kept, contests, losses, problem = check_facts(
            self.gh.check_runs(head), head
        )
        if problem is not None:
            raise RuntimeError(
                f"the check-runs read for {head[:7]} was refused: {problem}"
            )
        verdict = merge_verdict(kept, None, contests=contests, losses=losses)
        return verdict.fields["checks"], list(verdict.fields.get("failing") or [])

    def evaluate(self, pr: dict, dry_run: bool = False) -> str:
        head = pr["head_sha"]
        commit = self.gh.head_commit(head)
        checks, failing = self._checks_state(head)
        directive = carries_directive(commit["message"])
        stamps = [parse_time(pr["updated_at"])]
        if commit.get("date"):
            stamps.append(parse_time(commit["date"]))
        age = self.now - max(stamps)
        zero_past_grace = checks == "empty" and not pr["draft"] and age >= self.grace
        comments = self.gh.pr_comments(pr["number"])

        # Head movement is the head commit's own date: a push that moves
        # the branch replaces the head, while comments, labels and polls
        # — the owner's activity — never do.
        moved = parse_time(commit["date"]) if commit.get("date") else None
        idle = (self.now - moved) if moved is not None else None
        conflicted = pr.get("mergeable_state") == "dirty"
        # Settled-red standing unmoved is a stall (issue
        # #1009): the union verdict reads ``red`` only
        # when a failure stands settled — an unsettled
        # read is a wait, never a colour — so this leg
        # names no head whose runs are still in flight.
        standing_red = checks == "red"
        cure_ready = (not pr["draft"]
                      and (conflicted or zero_past_grace or standing_red)
                      and idle is not None and idle >= self.stale)

        block = self._block_leg(pr, comments, directive,
                                zero_past_grace, checks, age, dry_run)
        cure = self._cure_leg(pr, comments, cure_ready, moved, idle,
                              conflicted, zero_past_grace, dry_run,
                              standing_red=standing_red, failing=failing)
        parts = [p for p in (block, cure) if p and p != "clean"]
        return "+".join(parts) if parts else "clean"

    def _block_leg(self, pr: dict, comments: list[dict],
                   directive: bool, zero_past_grace: bool, checks: str,
                   age: timedelta, dry_run: bool) -> str:
        number, head = pr["number"], pr["head_sha"]
        finding = directive or zero_past_grace
        blocked_head, lifted = self._block_state(comments)
        standing = blocked_head is not None and not lifted

        if finding:
            if standing and blocked_head == head:
                return "already-blocked"
            if not dry_run:
                self.gh.comment(number, self._block_text(pr, age, directive, zero_past_grace))
                if self.label not in pr["labels"]:
                    self.gh.add_label(number, self.label)
            return "blocked"
        if standing:
            if checks != "green":
                # The head has not read settled and green
                # under the union verdict — a contested
                # head (a failure dominating, a green run
                # set aside) or a judged run still in
                # flight. The block holds: a failure is a
                # flag, an unsettled run a wait, and
                # neither is the sweep's to lift over.
                return "block-held"
            if not dry_run:
                self.gh.comment(number, self._lift_text(pr))
                if self.label in pr["labels"]:
                    self.gh.remove_label(number, self.label)
            return "lifted"
        if self.label in pr["labels"]:
            # The label without the sweep's block under it is a person's
            # act, not the sweep's to lift.
            return "label-not-ours"
        return "clean"

    def _cure_leg(self, pr: dict, comments: list[dict], cure_ready: bool,
                  moved: datetime | None, idle: timedelta | None,
                  conflicted: bool, zero_past_grace: bool,
                  dry_run: bool, standing_red: bool = False,
                  failing: list[str] | None = None) -> str | None:
        number, head = pr["number"], pr["head_sha"]
        cured_head, lifted = self._cure_state(comments)
        standing = cured_head is not None and not lifted

        if cure_ready:
            if standing and cured_head == head:
                return "already-cure-ready"
            if not dry_run:
                self.gh.comment(number, self._cure_text(pr, moved, idle,
                                                        conflicted,
                                                        zero_past_grace,
                                                        standing_red,
                                                        failing))
                if self.cure_label not in pr["labels"]:
                    self.gh.add_label(number, self.cure_label)
            return "cure-ready"
        if standing:
            if not dry_run:
                self.gh.comment(number, self._cure_lift_text(pr))
                if self.cure_label in pr["labels"]:
                    self.gh.remove_label(number, self.cure_label)
            return "cure-lifted"
        if self.cure_label in pr["labels"]:
            # The label without the sweep's naming under it is a person's
            # act, not the sweep's to lift.
            return "cure-label-not-ours"
        return None

    def sweep(self, dry_run: bool = False) -> list[tuple[int, str]]:
        return [(pr["number"], self.evaluate(pr, dry_run)) for pr in self.gh.open_prs()]


# ---------- the real GitHub client ----------

class Gh:
    def __init__(self, repo: str, token: str, api: str = "https://api.github.com"):
        self.repo, self.token, self.api = repo, token, api.rstrip("/")

    def _req(self, method: str, path: str, body: dict | None = None, params: dict | None = None):
        url = f"{self.api}{path}" + (("?" + urllib.parse.urlencode(params)) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json", "User-Agent": "gameright-pr-sweep"})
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

    def open_prs(self) -> list[dict]:
        return [{"number": p["number"], "draft": bool(p.get("draft")),
                 "head_sha": p["head"]["sha"],
                 "mergeable_state": p.get("mergeable_state"),
                 "labels": [l["name"] for l in p["labels"]],
                 "updated_at": p["updated_at"],
                 "author": p["user"]["login"]}
                for p in self._pages(f"/repos/{self.repo}/pulls", {"state": "open"})]

    def pr_comments(self, n: int) -> list[dict]:
        return [{"id": c["id"], "user": c["user"], "body": c.get("body") or "", "created_at": c["created_at"]}
                for c in self._pages(f"/repos/{self.repo}/issues/{n}/comments")]

    def comment(self, n: int, body: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/comments", {"body": body})

    def add_label(self, n: int, label: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/labels", {"labels": [label]})

    def remove_label(self, n: int, label: str) -> None:
        self._req("DELETE", f"/repos/{self.repo}/issues/{n}/labels/{urllib.parse.quote(label)}")

    def head_commit(self, sha: str) -> dict:
        d, _ = self._req("GET", f"/repos/{self.repo}/commits/{sha}")
        commit = d["commit"]
        return {"message": commit.get("message") or "",
                "date": (commit.get("committer") or {}).get("date")}

    def check_runs(self, sha: str) -> dict:
        """The head's whole check-run read, in the
        canonical payload's shape. ``filter=all`` is
        load-bearing: the endpoint's default collapses
        the read to the newest run per name, which
        would set a failing run aside before the judge
        could see it — the dual-event shape of issue
        #865. Every page is gathered, so the judge
        reads the union."""
        runs, page = [], 1
        while True:
            d, _ = self._req(
                "GET", f"/repos/{self.repo}/commits/{sha}/check-runs",
                params={"filter": "all", "per_page": 100, "page": page})
            chunk = (d or {}).get("check_runs") or []
            runs += chunk
            if len(chunk) < 100:
                return {"total_count": len(runs), "check_runs": runs}
            page += 1


# ---------- the command handler ----------

def _event_dry_run() -> bool:
    """The generated workflow's dry-run input, read from the
    event payload the runner hands the command — the
    placeholder's proven route for the dispatch input."""
    path = os.environ.get("GITHUB_EVENT_PATH") or ""
    if not path:
        return False
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return (event.get("inputs") or {}).get("dry_run") == "true"


def pr_sweep(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status pr-sweep``: walk the
    repo's open PRs once, act and report per PR, and print
    the pass's record. The sweep's own failures (no repo,
    no token, unreadable settings, an API error) refuse
    in plain words; findings are the report, never the
    command's failure."""
    root_raw = str(getattr(ctx.args, "root", "") or "")
    root = Path(root_raw).expanduser() if root_raw else Path.cwd()
    dry_run = bool(getattr(ctx.args, "dry_run", False)) or _event_dry_run()
    for gate in (
        github_stand_down(
            root, "The PR sweep",
            "the sweep of the repo's open pull requests"),
        read_only_stand_down(
            root, "The PR sweep", "its acts on the board")
        if not dry_run else None,
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            state = (
                "refused" if gate.fields.get("posture_problem")
                else "stood-down"
            )
            return gate.status, {"state": state, **gate.fields}
    try:
        cfg = load_config(root)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        ctx.out.line(f"PR sweep refused: the settings at {root / CONFIG_REL} cannot be read ({exc}). Nothing was swept.")
        return "FAIL", {"state": "refused", "error": "bad-config"}
    repo = str(getattr(ctx.args, "repo", "") or "").strip() or os.environ.get("GITHUB_REPOSITORY", "")
    if not repo or "/" not in repo:
        ctx.out.line(
            "PR sweep refused: no repo is named — pass --repo OWNER/REPO "
            "or run where GITHUB_REPOSITORY names it. Nothing was swept."
        )
        return "FAIL", {"state": "refused", "error": "no-repo"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token:
        ctx.out.line(
            "PR sweep refused: no GitHub token stands in the environment "
            "(GITHUB_TOKEN, else GH_TOKEN) — the sweep reads and acts "
            "through the GitHub API. Nothing was swept."
        )
        return "FAIL", {"state": "refused", "error": "no-token"}
    gh = Gh(repo, token, os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    try:
        results = PrSweep(gh, cfg).sweep(dry_run=dry_run)
    except RuntimeError as exc:
        ctx.out.line(f"PR sweep failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    counts: dict[str, int] = {}
    findings: list[str] = []
    for number, what in results:
        ctx.out.line(f"#{number}: {what}")
        for part in what.split("+"):
            counts[part] = counts.get(part, 0) + 1
        if what != "clean":
            findings.append(f"- #{number}: {what}")
    blocked = (counts.get("blocked", 0) + counts.get("already-blocked", 0)
               + counts.get("block-held", 0))
    cure = counts.get("cure-ready", 0) + counts.get("already-cure-ready", 0)
    mode = " (dry run: nothing was changed)" if dry_run else ""
    ctx.out.line(
        f"PR sweep over {repo}: {len(results)} open PR(s); "
        f"{blocked} blocked, {cure} cure-ready{mode}."
    )
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY") or ""
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as handle:
                handle.write(f"## PR sweep ({repo})\n\n")
                handle.write(
                    f"{len(results)} open PR(s); {blocked} blocked, "
                    f"{cure} cure-ready{mode}.\n"
                )
                if findings:
                    handle.write("\n" + "\n".join(findings) + "\n")
        except OSError:
            pass
    return "PASS", {
        "state": "swept",
        "repo": repo,
        "prs": len(results),
        "blocked": blocked,
        "cure_ready": cure,
        "dry_run": dry_run,
    }
