"""Shared fixtures for the GitHub adapter suites: the payload
and record builders, the stated CONFIG, the reading
clock. Split out at the file cap — the adapter's three test
suites (webhook intake, poll differ, live source) share one
fixture vocabulary, as the module's three joints share one.
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import github_live as gl
from gameright.signal import github_webhook as gw
from gameright.signal import githubadapter as ga
from gameright.signal.envelope import hash_record
from gameright.signal.sources import FixtureGitHub, IssueRecord, PRRecord

NOW = 1_800_000_000.0
DD = "ViraXVespa/DepthDriver"
GR = "ViraXVespa/GameRight"

CONFIG = ga.AdapterConfig(
    repos=(DD, GR),
    # The fixture deployment declares its principal, as a
    # deployment does: the board owner's login.
    principal_login="ViraXVespa",
    claim_boards={DD: ga.CLAIM_VIA_LABEL, GR: ga.CLAIM_VIA_COMMENT},
)

E = ga.parse_ts  # an ISO string as the epoch the records carry


def types(events):
    return [event.type for event in events]


# ----------------------------------------------------------------
# Webhook fixtures
# ----------------------------------------------------------------


def issue_payload(action, *, number=7, state="open", updated="2026-12-17T05:00:00Z",
                  created="2026-12-17T04:00:00Z", closed_at=None, label=None, repo=DD):
    payload = {
        "action": action,
        "repository": {"full_name": repo},
        "issue": {
            "number": number,
            "title": "A fixture issue",
            "state": state,
            "labels": [],
            "created_at": created,
            "updated_at": updated,
            "closed_at": closed_at,
            "html_url": f"https://github.com/{repo}/issues/{number}",
        },
    }
    if label:
        payload["label"] = {"name": label}
    return payload


def comment_payload(*, author="SomeWorker", body="a note", on_pr=False,
                    comment_id=4242, repo=GR, number=9):
    issue = {"number": number, "title": "A fixture issue"}
    if on_pr:
        issue["pull_request"] = {"url": "https://api.github.com/x"}
    return {
        "action": "created",
        "repository": {"full_name": repo},
        "issue": issue,
        "comment": {
            "id": comment_id,
            "body": body,
            "user": {"login": author},
            "created_at": "2026-12-17T05:10:00Z",
            "html_url": f"https://github.com/{repo}/issues/{number}#issuecomment-{comment_id}",
        },
    }


def pr_payload(action, *, number=11, merged=False, sha="abc1234def",
               merged_at=None, repo=DD):
    return {
        "action": action,
        "repository": {"full_name": repo},
        "pull_request": {
            "number": number,
            "title": "A fixture PR",
            "state": "closed" if action == "closed" else "open",
            "merged": merged,
            "created_at": "2026-12-17T04:30:00Z",
            "updated_at": "2026-12-17T05:20:00Z",
            "merged_at": merged_at,
            "head": {"sha": sha},
            "html_url": f"https://github.com/{repo}/pull/{number}",
        },
    }


def run(conclusion=None, status="COMPLETED"):
    return {"status": status, "conclusion": conclusion}


def check_run_payload(*, action="completed", sha="abc1234def", prs=(11,),
                      status="completed", conclusion="failure",
                      completed_at="2026-12-17T05:20:00Z", name="tests",
                      run_id=101, suite_id=55, repo=DD):
    """One check_run delivery in the REST payload's shape: the
    delivery's own run, its suite, and the PRs standing on its
    head. The head's whole check set is NOT in the payload —
    that is the derivation's live read, stubbed per test."""
    return {
        "action": action,
        "repository": {"full_name": repo},
        "check_run": {
            "id": run_id,
            "name": name,
            "head_sha": sha,
            "status": status,
            "conclusion": conclusion,
            "completed_at": completed_at,
            "check_suite": {"id": suite_id},
            "pull_requests": [
                {"number": n,
                 "head": {"ref": "seat/fixture", "sha": sha},
                 "base": {"ref": "main", "sha": "0000000aaa"}}
                for n in prs
            ],
            "html_url": f"https://github.com/{repo}/runs/{run_id}",
        },
    }


def checks_facts(runs, suites):
    """A checks_reader stub standing on stated facts: the
    (runs, suites) a live read of the head would return."""
    def read(repo, sha):
        return runs, suites
    return read


def make_issue(repo=DD, number=7, **overrides):
    fields = dict(
        repo=repo, number=number, title="A fixture issue", state="open",
        created_at=E("2026-12-17T04:00:00Z"),
    )
    fields.update(overrides)
    return IssueRecord(**fields)


def make_pr(repo=DD, number=11, **overrides):
    fields = dict(
        repo=repo, number=number, title="A fixture PR", state="open",
        created_at=E("2026-12-17T04:30:00Z"), head_sha="abc1234def",
        mergeable=True, checks="none",
    )
    fields.update(overrides)
    return PRRecord(**fields)


def baselined(board):
    """A board polled once: the baseline poll, which must be silent."""
    events, state = ga.poll_once(CONFIG, board, ga.PollState(), observed_at=NOW)
    assert events == [], f"baseline poll was not silent: {types(events)}"
    return state


def poll(board, state):
    return ga.poll_once(CONFIG, board, state, observed_at=NOW)
