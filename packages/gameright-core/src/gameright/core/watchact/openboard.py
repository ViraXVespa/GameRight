from __future__ import annotations

"""The opening act's board (issue #2534, leg 1):
every fact and effect the act stands on, gathered
through the caller's GitHub access — the landing
act's posture (its board is the act's only eye),
extended to the claim forms. A read that refuses
raises, and the act names its ground unreadable
rather than judging on a partial read.

The board's claims carriage is read from its
declarations, in the Understanding's order: the
repo's own claims settings where the board carries
its own bot (the ``.github/claims.yml`` a bot's
workflows name — DepthDriver's form); else the
status config's claims form for the repo (the
config at the run's root, the standing claim act's
own declarations): ``assignment`` reads the derived
hold through the config's domain leg and effects
nothing; ``comment`` effects the claim through the
standing claim act itself; ``off`` declines, as the
claim act declines.
"""
import re
from datetime import datetime, timezone
from pathlib import Path

from .. import statusclaim, statusclaimdomain, statuspacket
from .landingboard import _gh_json, _gh_text
from .open import bot_hold, claim_comment, latest_act


class ClaimReadProblem(Exception):
    """A claim read the act cannot perform, named in
    plain words by the caller — never judged past."""


def _comments(repo: str, issue: int) -> list[dict]:
    out: list[dict] = []
    page = 1
    while True:
        chunk = _gh_json(
            f"repos/{repo}/issues/{int(issue)}/comments"
            f"?per_page=100&page={page}")
        if not isinstance(chunk, list) or not chunk:
            return out
        out.extend(chunk)
        if len(chunk) < 100:
            return out
        page += 1


def claims_settings(repo: str) -> str:
    """The repo's own claims settings text, or ""
    when the repo carries none — the bot-form
    board's declaration, read from the repo itself
    (the sweep labels' pattern)."""
    try:
        return _gh_text(
            f"repos/{repo}/contents/.github/claims.yml")
    except RuntimeError:
        return ""


def _settings_label(settings: str) -> str:
    match = re.search(r"^label:\s*(\S+)\s*$", settings, re.M)
    return match.group(1) if match else "claimed"


def _watch(root: Path, requester: str):
    config, problems = statuspacket.load_config(root)
    if problems:
        raise ClaimReadProblem(
            "the status config at the run's root does "
            "not load: " + "; ".join(problems))
    return statuspacket.resolve_watch(
        config, requester or statuspacket.DEFAULT_REQUESTER,
        [], "", "")


def default_forms(root: Path, requester: str = ""):
    """The run's form read: a callable naming one
    repo's claims form — "bot", "assignment",
    "comment" or "off" — from its declarations."""
    watch = _watch(root, requester)

    def forms(repo: str) -> str:
        if claims_settings(repo):
            return "bot"
        if watch.claims_mode_for(repo) == "off":
            return "off"
        return watch.claims_form_for(repo)

    return forms


def default_issue_facts(repo: str, issue: int) -> dict:
    """The issue's standing facts the act judges
    before any claim leg: its state and labels."""
    obj = _gh_json(f"repos/{repo}/issues/{int(issue)}")
    return {
        "state": obj.get("state") or "",
        "labels": [str(label.get("name") or "")
                   for label in obj.get("labels") or []],
        "assignees": obj.get("assignees") or [],
    }


def default_account() -> str:
    """The acting account's login — the holder a
    bot-form board's ledger reads."""
    obj = _gh_json("user")
    login = str(obj.get("login") or "")
    if not login:
        raise ClaimReadProblem(
            "the acting account's login cannot be read")
    return login


def default_bot_claim(repo: str, issue: int, facts: dict,
                      agent: str, title: str) -> dict:
    """The bot-form claim leg: read the issue's
    ledger in the board bot's own form; proceed on
    the acting account's standing hold; refuse on
    another's; where none stands, post the canonical
    claim comment and verify it stands as the latest
    binding act. The bot effects the assignment and
    the label on its own event run — the comment is
    the claim's substance, and the verification reads
    the substance, not the bot's cache."""
    account = default_account()
    label = _settings_label(claims_settings(repo))
    comments = _comments(repo, issue)
    holder, via = bot_hold(facts, comments, label)
    if holder:
        return {"standing": "own" if holder == account
                else "other", "holder": holder, "via": via}
    kind, actor, _comment = latest_act(comments)
    if kind == "claim" and actor:
        # A claim comment stands whose label has not
        # landed: the first claim wins in the board's
        # own read, labelled or not.
        return {"standing": "own" if actor == account
                else "other", "holder": actor, "via": "claim"}
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    _gh_json(
        f"repos/{repo}/issues/{int(issue)}/comments",
        method="POST",
        fields={"body": claim_comment(agent, title, today)})
    kind, actor, _comment = latest_act(_comments(repo, issue))
    if kind == "claim" and actor == account:
        return {"standing": "effected", "holder": account,
                "via": "claim"}
    return {"standing": "other",
            "holder": actor or "", "via": "claim"}


def default_derived_claims(root: Path, requester: str = ""):
    """The assignment-form claim leg's read: a
    callable returning the derived holds standing on
    one issue, through the status config's domain
    leg — the layer's claim derivation, answered at
    the source. No leg declared is a read the act
    cannot perform, named as such."""
    watch = _watch(root, requester)

    def derived(repo: str, issue: int) -> list[dict]:
        try:
            read = statusclaimdomain.open_read(
                watch.claims_domain)
        except statusclaimdomain.ReadProblem as exc:
            raise ClaimReadProblem(str(exc)) from exc
        if read is None:
            raise ClaimReadProblem(
                "no domain claims leg is declared in "
                "the status config at the run's root, "
                "so the derived hold cannot be read — "
                "the act does not manufacture one")
        try:
            claims, _span = read.standing_claims()
        except statusclaimdomain.ReadProblem as exc:
            raise ClaimReadProblem(str(exc)) from exc
        return [claim for claim in claims
                if claim.get("repo") == repo
                and int(claim.get("issue") or 0) == int(issue)]

    return derived


def default_comment_claim(root: Path, requester: str = ""):
    """The comment-form claim leg: the standing claim
    act itself, run in-process — its guards are the
    opening's guards (another's live claim refuses
    naming the holder; a closed issue refuses; the
    act effects or completes the claim and verifies
    it standing before the opening proceeds)."""

    def comment_claim(repo: str, issue: int, agent: str,
                      batch: str) -> dict:
        found = statusclaim.run_claim(
            root,
            requester=requester
            or statuspacket.DEFAULT_REQUESTER,
            repo=repo, issue=int(issue), agent=agent,
            batch=batch, note="")
        return {"ok": found.status == "PASS",
                "error": str(found.fields.get("error") or ""),
                "lines": list(found.lines)}

    return comment_claim


def default_create(repo: str, branch: str, base: str,
                   title: str, body: str) -> dict:
    """Create the PR through the API, from the branch
    as it stands on the board."""
    if not base:
        base = str(_gh_json(f"repos/{repo}").get(
            "default_branch") or "main")
    obj = _gh_json(
        f"repos/{repo}/pulls", method="POST",
        fields={"title": title, "head": branch,
                "base": base, "body": body})
    return {"number": int(obj.get("number") or 0),
            "node_id": str(obj.get("node_id") or ""),
            "url": str(obj.get("html_url") or "")}


_ARM_QUERY = (
    "mutation($id: ID!) { enablePullRequestAutoMerge"
    "(input: {pullRequestId: $id, mergeMethod: MERGE})"
    " { pullRequest { number } } }")


def default_arm(repo: str, pr: int, node_id: str):
    """Arm auto-merge on the created PR (the GraphQL
    arming the house's hands perform, mechanized) and
    read the arming back from the board: (armed,
    detail). An arming that does not stand read back
    is not armed."""
    if not node_id:
        return False, "the created PR carries no node id"
    try:
        _gh_json("graphql", method="POST",
                 fields={"query": _ARM_QUERY, "id": node_id})
    except RuntimeError as exc:
        return False, str(exc)
    obj = _gh_json(f"repos/{repo}/pulls/{int(pr)}")
    if obj.get("auto_merge"):
        return True, ""
    return False, "the arming does not stand on the read-back"
