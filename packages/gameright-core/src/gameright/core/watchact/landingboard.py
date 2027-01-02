from __future__ import annotations

"""The standing landing act's board (issue #2188):
every fact the judgment reads, gathered through the
caller's GitHub access — the course board's posture
(``watchcourse.board``), the act's only eye. A read
that refuses raises, and the act names the board
unreadable rather than judging on a partial read.

One fact stands apart in its carriage: a named
card's Priority field standing (GR #3187) — the
REST faces carry no field values, so the board
reads it through the fields' GraphQL face under
its feature header, at the same asking as the
card's REST facts.
"""
import json
import re
import subprocess

from .landing import named_cards, standing_changes_requested


def _gh_json(path: str, *, method: str | None = None,
             fields: dict | None = None):
    argv = ["gh", "api", path]
    if method:
        argv += ["-X", method]
    for key, value in (fields or {}).items():
        argv += ["-f", f"{key}={value}"]
    proc = subprocess.run(argv, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"gh api {path} refused: "
            + (proc.stderr.strip().splitlines() or [""])[-1])
    return json.loads(proc.stdout)


def _gh_text(path: str) -> str:
    proc = subprocess.run(
        ["gh", "api", "-H", "Accept: application/vnd.github.raw+json",
         path], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"gh api {path} refused: "
            + (proc.stderr.strip().splitlines() or [""])[-1])
    return proc.stdout


def _gh_graphql(query: str, variables: dict):
    """One GraphQL read through the caller's GitHub
    access, under the issue-fields feature header —
    the fields' one read face (GR #3187, the route
    GR #3186 proved). A refusal raises, as every
    board read does."""
    argv = ["gh", "api", "graphql",
            "-H", "GraphQL-Features: issue_fields",
            "-f", f"query={query}"]
    for key, value in variables.items():
        argv += ["-F", f"{key}={value}"]
    proc = subprocess.run(argv, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            "gh api graphql refused: "
            + (proc.stderr.strip().splitlines() or [""])[-1])
    payload = json.loads(proc.stdout)
    if payload.get("errors"):
        raise RuntimeError(
            "gh api graphql refused: "
            + str(payload["errors"][0].get("message", "")))
    return payload.get("data") or {}


_PRIORITY_QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    issue(number: $number) {
      issueFieldValues(first: 20) {
        nodes {
          ... on IssueFieldSingleSelectValue {
            name
            field { ... on IssueFieldSingleSelect { name } }
          }
        }
      }
    }
  }
}
"""


def card_priority(repo: str, number: int) -> str:
    """A card's Priority field standing, read at the
    asking (GR #3187): the standing value's name, or
    an empty string where the field stands unset —
    absence is the unset standing, on this face as
    on the layer's record."""
    owner, _, name = repo.partition("/")
    data = _gh_graphql(_PRIORITY_QUERY, {
        "owner": owner, "name": name, "number": int(number)})
    issue = (data.get("repository") or {}).get("issue") or {}
    values = (issue.get("issueFieldValues") or {}).get("nodes") or []
    for node in values:
        if ((node.get("field") or {}).get("name") == "Priority"
                and node.get("name")):
            return str(node["name"])
    return ""


def sweep_labels(repo: str) -> dict:
    """The sweep's block and cure labels, read from
    its own settings in the PR's repo (.github/
    pr-sweep.yml, issue #838) — the labels' one home,
    read at act time, never restated here."""
    text = _gh_text(f"repos/{repo}/contents/.github/pr-sweep.yml")
    found = {}
    for key, name in (("label", "block"), ("cure_label", "cure")):
        match = re.search(rf"^{key}:\s*(\S+)\s*$", text, re.M)
        if match:
            found[name] = match.group(1)
    if len(found) != 2:
        raise RuntimeError(
            "the sweep settings name no block/cure label pair")
    return found


def default_board(repo: str, pr: int) -> dict:
    """The production board read: the PR, its head's
    check runs in the verdict core's shape, the base
    branch protection's required contexts, the PR's
    reviews, the named cards' facts, and the sweep's
    labels — every leg the judgment reads."""
    pr_obj = _gh_json(f"repos/{repo}/pulls/{int(pr)}")
    sha = (pr_obj.get("head") or {}).get("sha") or ""
    payload = _gh_json(
        f"repos/{repo}/commits/{sha}/check-runs?per_page=100")
    runs = [{
        "name": run.get("name") or "",
        "status": run.get("status") or "",
        "conclusion": run.get("conclusion"),
        "head_sha": run.get("head_sha") or sha,
    } for run in payload.get("check_runs") or []]
    base = (pr_obj.get("base") or {}).get("ref") or "main"
    protection = _gh_json(
        f"repos/{repo}/branches/{base}/protection/"
        "required_status_checks")
    required = list(protection.get("contexts") or [])
    reviews = _gh_json(
        f"repos/{repo}/pulls/{int(pr)}/reviews?per_page=100")
    cards = {}
    for number in named_cards(str(pr_obj.get("body") or "")):
        issue = _gh_json(f"repos/{repo}/issues/{number}")
        cards[number] = {
            "state": issue.get("state") or "",
            "labels": [str(label.get("name") or "")
                       for label in issue.get("labels") or []],
            # The card's Priority field standing, the
            # emergency mark's card leg since GR
            # #3187, read through the fields' own
            # face at the same asking.
            "priority": card_priority(repo, number),
        }
    return {
        "number": int(pr),
        "state": pr_obj.get("state") or "",
        "base_ref": base,
        "draft": bool(pr_obj.get("draft")),
        "labels": [str(label.get("name") or "")
                   for label in pr_obj.get("labels") or []],
        "body": pr_obj.get("body") or "",
        "head_sha": sha,
        "runs": runs,
        "required": required,
        "cards": cards,
        "changes_requested": standing_changes_requested(reviews),
        "sweep_labels": sweep_labels(repo),
        "mergeable": pr_obj.get("mergeable"),
        "mergeable_state": pr_obj.get("mergeable_state"),
    }


def default_face(repo: str, pr: int) -> list[str]:
    """The PR's standing comment bodies, for the
    act's own dedupe: its statement for a head is
    read before any second act over that head."""
    comments = _gh_json(
        f"repos/{repo}/issues/{int(pr)}/comments?per_page=100")
    return [str(comment.get("body") or "") for comment in comments]


def default_merge(repo: str, pr: int, sha: str) -> tuple[bool, str]:
    """The merge itself, by merge commit, naming the
    judged head: a head that moved under the act
    refuses the merge on the platform's own guard.
    Returns (merged, the merge sha or the refusal)."""
    try:
        merged = _gh_json(
            f"repos/{repo}/pulls/{int(pr)}/merge",
            method="PUT",
            fields={"merge_method": "merge", "sha": sha})
    except RuntimeError as exc:
        return False, str(exc)
    return bool(merged.get("merged")), str(merged.get("sha") or "")
