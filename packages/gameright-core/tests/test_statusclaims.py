"""The claims ledger (issue #508): the full §3 grammar and
its malformed class, the per-issue ledger — supersession,
lapse over the protocol's 2 hours on both halves (progress
note and referencing PR), the rival-claim activity pin, the
#493 correction-note pin — the section's states, the
standalone run's refusals and its untouched watermarks, and
the report path's structured section.

Every GitHub read is fixture output injected by patching the
gh seams, as in test_statusactive. Windows are pinned by
passing an explicit run instant. No test touches the network.
"""
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, found, mcp, statusclaims, statuspacket, statustool
from gameright.core.registry import Context, Registry
from gameright.core.contract import Reporter
from gameright.core.statusclaims import (
    compute_section,
    issue_ledger,
    parse_claim_record,
    run_claims_check,
)
from gameright.core.statuspacket import build_packet
from gameright.core.statusreport import build_report

NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)

AGENT_A = "Desk A (Marty, Muse for Vira) — account acme"
AGENT_B = "Desk B (Marty, Muse for Vira) — account acme"


def claim_body(agent=AGENT_A, row="core — batch: solo", date="2026-01-16"):
    return f"/claim\nAgent: {agent}\nRow: {row}\nDate: {date}\n"


def comment(body, at):
    return {"body": body, "createdAt": at}


def issue(number, state="OPEN", created="2026-01-01T00:00:00Z", closed=None):
    return {
        "number": number, "title": f"Issue {number}", "state": state,
        "createdAt": created, "closedAt": closed,
    }


def pr(number, title=None, body="", created="2026-01-01T00:00:00Z",
       updated=None, state="OPEN"):
    return {
        "number": number, "title": title or f"PR {number}",
        "body": body, "state": state, "createdAt": created,
        "updatedAt": updated or created,
    }


class FakeGh:
    """The seams' fixture, as in test_statusmechanism: list
    reads by repo — comment-carrying open issues known by the
    --json field list, plain issues, and PRs. A repo mapped
    to None answers the JSON null, as a failed read parses."""

    def __init__(self, issues=None, prs=None, comments=None):
        self.issues = issues or {}
        self.prs = prs or {}
        self.comments = comments or {}

    def __call__(self, *args):
        verb, action = args[0], args[1]
        repo = args[args.index("--repo") + 1]
        fields = args[args.index("--json") + 1] if "--json" in args else ""
        if verb == "issue" and "comments" in fields:
            data = self.comments.get(repo, [])
        elif verb == "issue":
            data = self.issues.get(repo, [])
        else:
            data = self.prs.get(repo, [])
        return json.dumps(data)


def _current_published(dist):
    """The PyPI seam's fixture (issue #566): the running build
    is the current published release, so packet builds in this
    suite never touch the network and the tool section's state
    is deterministic."""
    return {
        "latest": statustool.__version__,
        "versions": [statustool.__version__],
    }

def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statuspacket.ghseam, "_gh_on_path", lambda: True),
        mock.patch.object(statustool, "_pypi_read", _current_published),
    )


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


class GrammarTests(unittest.TestCase):
    def test_a_full_claim_parses(self):
        parsed = parse_claim_record(claim_body())
        self.assertEqual(parsed["agent"], AGENT_A)
        self.assertEqual(parsed["row"], "core")
        self.assertEqual(parsed["batch"], "solo")
        self.assertEqual(parsed["door"], "")
        self.assertEqual(parsed["date"], "2026-01-16")

    def test_the_door_form_parses(self):
        parsed = parse_claim_record(
            claim_body(row="none — door:docs")
        )
        self.assertEqual(parsed["row"], "none")
        self.assertEqual(parsed["door"], "docs")
        self.assertEqual(parsed["batch"], "")

    def test_an_address_form_claim_parses(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: status — batch: solo\n"
            "Date: 2026-01-16\n"
        )
        self.assertNotIn("malformed", parsed)
        self.assertEqual(parsed["door"], "status")
        self.assertEqual(parsed["job"], "")
        self.assertEqual(parsed["batch"], "solo")
        self.assertEqual(parsed["row"], "none")

    def test_an_address_door_job_parses_the_door(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: status.claims — batch: solo\n"
            "Date: 2026-01-16\n"
        )
        self.assertEqual(parsed["door"], "status")
        self.assertEqual(parsed["job"], "claims")
        self.assertEqual(parsed["batch"], "solo")

    def test_an_address_exception_is_not_a_door(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: programme\nDate: 2026-01-16\n"
        )
        self.assertEqual(parsed["exception"], "programme")
        self.assertEqual(parsed["door"], "")
        self.assertEqual(parsed["row"], "none")

    def test_address_and_row_must_name_the_same_claim(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: status — batch: solo\n"
            "Row: none — door:status\n"
            "Date: 2026-01-16\n"
        )
        self.assertIn("same claim", parsed["malformed"])

    def test_agreeing_address_and_row_parse(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: status\n"
            "Row: none — door:status\n"
            "Date: 2026-01-16\n"
        )
        self.assertEqual(parsed["door"], "status")
        self.assertEqual(parsed["batch"], "")

    def test_a_supplied_door_set_rejects_a_task_group_name(self):
        parsed = parse_claim_record(
            claim_body(row="none — door:claims"),
            doors={"status"},
        )
        self.assertIn("design/routes.yaml", parsed["malformed"])
        self.assertIn("task-group", parsed["malformed"])

    def test_a_supplied_door_set_accepts_a_named_door(self):
        parsed = parse_claim_record(
            claim_body(row="none — door:status"),
            doors={"status"},
        )
        self.assertEqual(parsed["door"], "status")

    def test_the_reader_keeps_a_historical_door_token(self):
        # No door set: a past claim stays a claim. The
        # claim act is what refuses a new one.
        parsed = parse_claim_record(
            claim_body(row="none — door:claims")
        )
        self.assertEqual(parsed["door"], "claims")
        self.assertNotIn("malformed", parsed)

    def test_a_row_without_a_batch_parses(self):
        parsed = parse_claim_record(claim_body(row="gameright-core"))
        self.assertEqual(parsed["row"], "gameright-core")
        self.assertEqual(parsed["batch"], "")

    def test_a_missing_agent_is_malformed(self):
        parsed = parse_claim_record(
            "/claim\nRow: core — batch: solo\nDate: 2026-01-16\n"
        )
        self.assertIn("Agent", parsed["malformed"])

    def test_an_empty_agent_is_malformed(self):
        parsed = parse_claim_record(
            "/claim\nAgent: \nRow: core — batch: solo\nDate: 2026-01-16\n"
        )
        self.assertIn("Agent", parsed["malformed"])

    def test_a_missing_row_is_malformed(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\nDate: 2026-01-16\n"
        )
        self.assertIn("Row", parsed["malformed"])

    def test_a_missing_date_is_malformed(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\nRow: core — batch: solo\n"
        )
        self.assertIn("Date", parsed["malformed"])

    def test_an_unreal_date_is_malformed(self):
        parsed = parse_claim_record(claim_body(date="2026-02-30"))
        self.assertIn("Date", parsed["malformed"])

    def test_a_misshapen_date_is_malformed(self):
        parsed = parse_claim_record(claim_body(date="Jan 16 2026"))
        self.assertIn("Date", parsed["malformed"])

    def test_a_door_form_naming_no_door_is_malformed(self):
        parsed = parse_claim_record(claim_body(row="none — door:"))
        self.assertIn("door", parsed["malformed"])

    def test_a_plain_comment_is_not_a_claim(self):
        self.assertIsNone(parse_claim_record("Working on this now."))

    def test_a_claim_must_open_the_comment(self):
        body = "Quoting the format:\n" + claim_body()
        self.assertIsNone(parse_claim_record(body))


class LedgerTests(unittest.TestCase):
    def ledger(self, comments, prs=(), number=5):
        return issue_ledger(number, comments, list(prs), NOW)

    def test_an_address_form_claim_holds(self):
        body = (
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: status.claims — batch: solo\n"
            "Date: 2026-01-16\n"
        )
        entry = self.ledger(
            [comment(body, "2026-01-16T11:00:00Z")]
        )
        self.assertEqual(entry["verdict"], "held")
        claim = entry["claims"][0]
        self.assertEqual(claim["state"], "standing")
        self.assertEqual(claim["door"], "status")
        self.assertEqual(claim["job"], "claims")
        self.assertEqual(claim["batch"], "solo")
        self.assertEqual(entry["malformed"], [])

    def test_one_live_claim_holds(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-16T11:00:00Z")]
        )
        self.assertEqual(entry["verdict"], "held")
        claim = entry["claims"][0]
        self.assertEqual(claim["state"], "standing")
        self.assertEqual(claim["since"], "2026-01-16T11:00:00Z")
        self.assertEqual(claim["superseded"], 0)

    def test_two_live_claims_collide_and_the_first_stands(self):
        entry = self.ledger(
            [
                comment(claim_body(AGENT_A), "2026-01-16T10:00:00Z"),
                comment(claim_body(AGENT_B), "2026-01-16T11:00:00Z"),
            ]
        )
        self.assertEqual(entry["verdict"], "collision")
        states = {c["agent"]: c["state"] for c in entry["claims"]}
        self.assertEqual(states[AGENT_A], "standing")
        self.assertEqual(states[AGENT_B], "colliding")

    def test_a_claim_lapses_without_activity(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-10T12:00:00Z")]
        )
        self.assertEqual(entry["verdict"], "lapsed")
        self.assertEqual(entry["claims"][0]["state"], "lapsed")

    def test_the_2h_boundary_is_included(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-16T10:00:00Z")]
        )
        self.assertEqual(entry["verdict"], "held")
        entry = self.ledger(
            [comment(claim_body(), "2026-01-16T09:59:59Z")]
        )
        self.assertEqual(entry["verdict"], "lapsed")

    def test_a_progress_note_keeps_the_claim_live(self):
        entry = self.ledger(
            [
                comment(claim_body(), "2026-01-10T12:00:00Z"),
                comment("Progress: the build is under way.",
                        "2026-01-16T11:00:00Z"),
            ]
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(
            entry["claims"][0]["last_activity"], "2026-01-16T11:00:00Z"
        )

    def test_a_referencing_pr_keeps_the_claim_live(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-10T12:00:00Z")],
            prs=[
                pr(7, body="Lands the fix. Closes #5",
                   created="2026-01-11T12:00:00Z",
                   updated="2026-01-16T11:00:00Z"),
            ],
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["prs"], [7])
        self.assertEqual(
            entry["claims"][0]["last_activity"], "2026-01-16T11:00:00Z"
        )

    def test_an_unrelated_pr_does_not_count(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-10T12:00:00Z")],
            prs=[
                pr(7, body="Closes #6", created="2026-01-11T12:00:00Z",
                   updated="2026-01-16T11:00:00Z"),
                pr(8, body="Closes #55", created="2026-01-11T12:00:00Z",
                   updated="2026-01-16T11:00:00Z"),
            ],
        )
        self.assertEqual(entry["verdict"], "lapsed")
        self.assertEqual(entry["claims"][0]["prs"], [])

    def test_a_pr_opened_before_the_claim_does_not_count(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-10T12:00:00Z")],
            prs=[
                pr(7, body="Closes #5", created="2026-01-09T12:00:00Z",
                   updated="2026-01-16T11:00:00Z"),
            ],
        )
        self.assertEqual(entry["verdict"], "lapsed")
        self.assertEqual(entry["claims"][0]["prs"], [])

    def test_a_rival_claim_is_not_activity_for_the_standing_claim(self):
        entry = self.ledger(
            [
                comment(claim_body(AGENT_A), "2026-01-14T00:00:00Z"),
                comment(claim_body(AGENT_B), "2026-01-16T11:00:00Z"),
            ]
        )
        # A's window closed on its own block alone (60 hours);
        # B's claim does not revive it, so B stands and there
        # is no collision to name.
        self.assertEqual(entry["verdict"], "held")
        states = {c["agent"]: c["state"] for c in entry["claims"]}
        self.assertEqual(states[AGENT_A], "lapsed")
        self.assertEqual(states[AGENT_B], "standing")

    def test_a_second_claim_after_the_first_lapsed_stands(self):
        entry = self.ledger(
            [
                comment(claim_body(AGENT_A), "2026-01-10T12:00:00Z"),
                comment(claim_body(AGENT_B), "2026-01-16T11:00:00Z"),
            ]
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][-1]["agent"], AGENT_B)

    def test_supersession_by_the_same_agent(self):
        entry = self.ledger(
            [
                comment(claim_body(row="core — batch: solo"),
                        "2026-01-10T12:00:00Z"),
                comment(claim_body(row="gameright-core — batch: solo"),
                        "2026-01-16T11:00:00Z"),
            ]
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(len(entry["claims"]), 1)
        claim = entry["claims"][0]
        self.assertEqual(claim["row"], "gameright-core")
        self.assertEqual(claim["since"], "2026-01-10T12:00:00Z")
        self.assertEqual(claim["claimed_at"], "2026-01-16T11:00:00Z")
        self.assertEqual(claim["superseded"], 1)
        self.assertEqual(claim["blocks"], 2)

    def test_a_correction_note_is_activity_not_amendment(self):
        # The #493 shape: a holder's prose note correcting the
        # claim's Row slug. It keeps the claim live as a
        # progress note; the parsed record stands as claimed,
        # because the ledger does not rewrite fields from prose.
        entry = self.ledger(
            [
                comment(claim_body(row="core — batch: solo"),
                        "2026-01-10T12:00:00Z"),
                comment(
                    "Record correction: this issue's claim names "
                    "its Row as `core`; the code-map system is "
                    "`gameright-core`, corrected by this "
                    "superseding note.",
                    "2026-01-16T11:00:00Z",
                ),
            ]
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["row"], "core")

    def test_a_malformed_attempt_is_named_and_is_activity(self):
        entry = self.ledger(
            [
                comment(claim_body(AGENT_A), "2026-01-10T12:00:00Z"),
                comment(
                    f"/claim\nAgent: {AGENT_B}\nRow: core — batch: solo\n",
                    "2026-01-16T11:00:00Z",
                ),
            ]
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(len(entry["malformed"]), 1)
        self.assertIn("Date", entry["malformed"][0]["defect"])

    def test_a_malformed_only_issue(self):
        entry = self.ledger(
            [
                comment(
                    "/claim\nRow: core — batch: solo\nDate: 2026-01-16\n",
                    "2026-01-16T11:00:00Z",
                )
            ]
        )
        self.assertEqual(entry["verdict"], "malformed")
        self.assertEqual(entry["claims"], [])
        self.assertIn("Agent", entry["malformed"][0]["defect"])

    def test_no_claim_comments_returns_none(self):
        entry = self.ledger(
            [comment("Just a discussion.", "2026-01-16T11:00:00Z")]
        )
        self.assertIsNone(entry)


def board(repo, entries=(), problem=""):
    return {
        "repo": repo,
        "issues": list(entries) if problem == "" else None,
        "problem": problem,
    }


class SectionTests(unittest.TestCase):
    def test_collision_state_and_counts(self):
        entry = issue_ledger(
            5,
            [
                comment(claim_body(AGENT_A), "2026-01-16T10:00:00Z"),
                comment(claim_body(AGENT_B), "2026-01-16T11:00:00Z"),
            ],
            [],
            NOW,
        )
        section = compute_section([board("acme/widgets", [entry])], NOW)
        self.assertEqual(section["state"], "collision")
        self.assertEqual(section["counts"]["collisions"], 1)
        self.assertEqual(section["counts"]["claims"], 2)
        lines = statusclaims.section_lines(section)
        self.assertTrue(any(AGENT_A in line for line in lines))
        self.assertTrue(any(AGENT_B in line for line in lines))

    def test_an_unread_board_is_unverified_never_zero(self):
        entry = issue_ledger(
            5,
            [comment(claim_body(), "2026-01-16T11:00:00Z")],
            [],
            NOW,
        )
        section = compute_section(
            [
                board("acme/widgets", [entry]),
                board("acme/gadgets", problem="could not read"),
            ],
            NOW,
        )
        self.assertEqual(section["state"], "partial")
        gadgets = section["repos"][1]
        self.assertEqual(gadgets["verdict"], "unverified")
        self.assertEqual(gadgets["issues"], [])
        self.assertEqual(section["counts"]["claims"], 1)

    def test_a_lapse_alone_flags(self):
        entry = issue_ledger(
            5,
            [comment(claim_body(), "2026-01-10T12:00:00Z")],
            [],
            NOW,
        )
        section = compute_section([board("acme/widgets", [entry])], NOW)
        self.assertEqual(section["state"], "flagged")
        self.assertEqual(section["counts"]["lapsed"], 1)

    def test_clean_and_empty_states(self):
        section = compute_section([board("acme/widgets")], NOW)
        self.assertEqual(section["state"], "clean")
        self.assertEqual(section["counts"]["claims"], 0)
        lines = statusclaims.section_lines(section)
        self.assertTrue(any("no claims stand" in line for line in lines))
        json.dumps(section)  # the section is packet-shaped: JSON-safe


CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
  - acme/gadgets
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
"""


def check_tree(config=CONFIG):
    return make_tree({"design/status.yaml": config})


def run_check(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch, pypi_patch = patched(gh)
    with gh_patch, path_patch, pypi_patch:
        return run_claims_check(root, **kwargs)


class StandaloneTests(unittest.TestCase):
    def test_a_collision_fails_and_names_both_claimants(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            comments={
                "acme/widgets": [
                    {
                        "number": 5,
                        "comments": [
                            comment(claim_body(AGENT_A),
                                    "2026-01-16T10:00:00Z"),
                            comment(claim_body(AGENT_B),
                                    "2026-01-16T11:00:00Z"),
                        ],
                    }
                ]
            }
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "collision")
        self.assertEqual(found.fields["collisions"], 1)
        text = "\n".join(found.lines)
        self.assertIn(AGENT_A, text)
        self.assertIn(AGENT_B, text)

    def test_a_lapse_alone_passes_flagged(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            comments={
                "acme/widgets": [
                    {
                        "number": 5,
                        "comments": [
                            comment(claim_body(), "2026-01-10T12:00:00Z")
                        ],
                    }
                ]
            }
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "flagged")
        self.assertEqual(found.fields["lapsed"], 1)

    def test_a_clean_ledger_passes_and_writes_nothing(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        state = root / "design" / "status-watermarks.json"
        state.write_text('{"version": 2, "watermarks": {}}\n',
                         encoding="utf-8")
        before = state.read_bytes()
        gh = FakeGh(
            comments={
                "acme/widgets": [
                    {
                        "number": 5,
                        "comments": [
                            comment(claim_body(), "2026-01-16T11:00:00Z")
                        ],
                    }
                ]
            }
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "clean")
        self.assertEqual(state.read_bytes(), before)
        self.assertFalse((root / "status-packet.json").exists())

    def test_no_claims_anywhere_passes_clean(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "clean")
        self.assertEqual(found.fields["claims"], 0)

    def test_an_unread_board_fails_as_partial(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(comments={"acme/gadgets": None})
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "partial")
        self.assertEqual(section["repos"][1]["verdict"], "unverified")

    def test_no_repos_refuses(self):
        tmp, root = check_tree(config="mode: rolling\n")
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-repos")
        self.assertIsNone(section)

    def test_a_bad_config_refuses(self):
        tmp, root = check_tree(
            config="bogus: 1\nrepos:\n  - acme/widgets\n"
        )
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(section)

    def test_handler_dispatch_and_mcp_classification(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "claims-check")
        self.assertFalse(mcp.command_writes(command, {}))
        args = SimpleNamespace(root=str(root), requester="hub", repo=None)
        stream = io.StringIO()
        ctx = Context(command, args, Reporter(stream), registry)
        gh_patch, path_patch, pypi_patch = patched(FakeGh())
        with gh_patch, path_patch, pypi_patch:
            status, fields = statusclaims.claims_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clean")


ROADMAP = """\
items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: b
    title: B
    milestone: M1
    status: planned
"""

REPORT_CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
requesters:
  hub:
    repos:
      - acme/widgets
    deadlines:
      game release: 2026-01-20T00:00:00Z
    checkpoint: checkpoint.md
checkouts:
  acme/widgets: checkout
"""

REPORT_CHECKPOINT = """\
# Driver checkpoint

## Program 1 — Widgets
Next step (live mechanism): the running worker advances PR #10 toward merge.

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report
"""


def report_tree():
    tmp, root = make_tree(
        {
            "design/status.yaml": REPORT_CONFIG,
            "checkout/design/roadmap.yaml": ROADMAP,
            "checkpoint.md": REPORT_CHECKPOINT,
        }
    )
    state = {
        "version": 2,
        "watermarks": {"hub": {"acme/widgets": "2026-01-15T12:00:00Z"}},
        "roadmaps": {
            "hub": {
                "acme/widgets": {"done": 1, "total": 2, "percent": 50}
            }
        },
    }
    (root / "design" / "status-watermarks.json").write_text(
        json.dumps(state), encoding="utf-8"
    )
    return tmp, root


class PacketSectionTests(unittest.TestCase):
    def test_plain_packet_carries_no_claims_section(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        gh_patch, path_patch, pypi_patch = patched(FakeGh())
        with gh_patch, path_patch, pypi_patch:
            _found, packet = build_packet(root, requester="hub", now=NOW)
        self.assertNotIn("claims", packet)

    def test_report_renders_the_ledger_and_carries_its_fields(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(3)]},
            prs={"acme/widgets": [pr(10)]},
            comments={
                "acme/widgets": [
                    {
                        "number": 3,
                        "comments": [
                            comment(claim_body(), "2026-01-16T11:00:00Z")
                        ],
                    }
                ]
            },
        )
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            found, text = build_report(root, requester="hub", now=NOW)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["claims_check"], "clean")
        self.assertEqual(found.fields["claims_collisions"], 0)
        self.assertIn("Claims check:", text)

    def test_report_names_a_collision_and_still_renders(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(3)]},
            prs={"acme/widgets": [pr(10)]},
            comments={
                "acme/widgets": [
                    {
                        "number": 3,
                        "comments": [
                            comment(claim_body(AGENT_A),
                                    "2026-01-16T10:00:00Z"),
                            comment(claim_body(AGENT_B),
                                    "2026-01-16T11:00:00Z"),
                        ],
                    }
                ]
            },
        )
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            found, text = build_report(root, requester="hub", now=NOW)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["claims_check"], "collision")
        self.assertEqual(found.fields["claims_collisions"], 1)
        self.assertIn(AGENT_A, text)
        self.assertIn(AGENT_B, text)


MODE_CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
  - acme/gadgets
claims_mode:
  default: read
  acme/gadgets: off
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
"""


class RecordingGh(FakeGh):
    """FakeGh, recording every repo whose claim-carrying
    issue read was served — the witness that an off board
    is not read at all, not merely not judged."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.claim_reads = []

    def __call__(self, *args):
        fields = args[args.index("--json") + 1] if "--json" in args else ""
        if args[0] == "issue" and "comments" in fields:
            self.claim_reads.append(args[args.index("--repo") + 1])
        return super().__call__(*args)


def colliding_gh():
    return RecordingGh(
        comments={
            "acme/gadgets": [
                {
                    "number": 5,
                    "comments": [
                        comment(claim_body(AGENT_A),
                                "2026-01-16T10:00:00Z"),
                        comment(claim_body(AGENT_B),
                                "2026-01-16T11:00:00Z"),
                    ],
                }
            ]
        }
    )


class ClaimsModeTests(unittest.TestCase):
    """The per-repo claims mode (issue #680): off skips the
    board entirely and names it off; read is today's
    behaviour, and an undeclared repo stands at read."""

    def test_an_off_board_is_not_read_and_not_judged(self):
        tmp, root = check_tree(config=MODE_CONFIG)
        self.addCleanup(tmp.cleanup)
        gh = colliding_gh()
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "clean")
        self.assertEqual(section["counts"]["collisions"], 0)
        gadgets = section["repos"][1]
        self.assertEqual(gadgets["verdict"], "off")
        self.assertEqual(gadgets["issues"], [])
        self.assertNotIn("acme/gadgets", gh.claim_reads)
        text = "\n".join(found.lines)
        self.assertIn("claims mode is off", text)
        self.assertIn("1 of them off", text)

    def test_the_same_board_at_read_collides_as_today(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = colliding_gh()
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "collision")
        self.assertIn("acme/gadgets", gh.claim_reads)

    def test_an_off_board_is_named_off_in_the_packet(self):
        tmp, root = make_tree({"design/status.yaml": MODE_CONFIG})
        self.addCleanup(tmp.cleanup)
        gh = colliding_gh()
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            _found, packet = build_packet(
                root, requester="hub", now=NOW, claims_ledger=True
            )
        claims = packet["claims"]
        self.assertEqual(claims["state"], "clean")
        self.assertEqual(claims["repos"][1]["verdict"], "off")
        self.assertEqual(claims["counts"]["claims"], 0)
        self.assertNotIn("acme/gadgets", gh.claim_reads)
        # The packet's own repo sections are untouched by the
        # mode: the board still stands in the packet as read.
        self.assertEqual(
            [entry["repo"] for entry in packet["repos"]],
            ["acme/widgets", "acme/gadgets"],
        )

    def test_a_profile_scalar_replaces_the_top_level_map(self):
        config = MODE_CONFIG.replace(
            "  hub:\n    repos:",
            "  hub:\n    claims_mode: read\n    repos:",
        )
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, colliding_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "collision")
        self.assertEqual(section["repos"][1]["verdict"], "read")

    def test_a_profile_scalar_off_turns_the_whole_pool_off(self):
        config = CONFIG.replace(
            "  hub:\n    repos:",
            "  hub:\n    claims_mode: off\n    repos:",
        )
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        gh = colliding_gh()
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "clean")
        self.assertEqual(
            [entry["verdict"] for entry in section["repos"]],
            ["off", "off"],
        )
        self.assertEqual(gh.claim_reads, [])
        self.assertIn("2 of them off", "\n".join(found.lines))

    def test_the_top_level_scalar_names_the_whole_pool(self):
        config = CONFIG + "claims_mode: off\n"
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        config_obj, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        watch = statuspacket.resolve_watch(config_obj, "hub", None, "")
        self.assertEqual(watch.claims_mode_for("acme/widgets"), "off")
        self.assertEqual(watch.claims_mode_for("acme/gadgets"), "off")

    def test_an_undeclared_repo_stands_at_read(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        watch = statuspacket.resolve_watch(config, "hub", None, "")
        self.assertEqual(watch.claims_mode_for("acme/widgets"), "read")
        self.assertEqual(watch.claims_mode_for("acme/elsewhere"), "read")

    def test_a_bad_mode_is_a_config_problem(self):
        config = CONFIG + "claims_mode: sideways\n"
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(section)
        self.assertTrue(
            any("claims modes are read and off" in line
                for line in found.lines)
        )

    def test_a_bad_map_key_is_a_config_problem(self):
        config = CONFIG + "claims_mode:\n  gadgets: off\n"
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        _config, problems = statuspacket.load_config(root)
        self.assertTrue(
            any("claims_mode names 'gadgets'" in problem
                for problem in problems)
        )

    def test_a_profile_map_is_refused(self):
        config = CONFIG.replace(
            "  hub:\n    repos:",
            "  hub:\n    claims_mode:\n      acme/gadgets: off\n    repos:",
        )
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        _config, problems = statuspacket.load_config(root)
        self.assertTrue(
            any("claims_mode is a mapping" in problem
                for problem in problems)
        )

    def test_an_off_board_beside_a_collision_stays_out_of_it(self):
        entry = issue_ledger(
            5,
            [
                comment(claim_body(AGENT_A), "2026-01-16T10:00:00Z"),
                comment(claim_body(AGENT_B), "2026-01-16T11:00:00Z"),
            ],
            [],
            NOW,
        )
        section = compute_section(
            [
                board("acme/widgets", [entry]),
                {"repo": "acme/gadgets", "issues": [],
                 "problem": "", "mode": "off"},
            ],
            NOW,
        )
        self.assertEqual(section["state"], "collision")
        self.assertEqual(section["counts"]["collisions"], 1)
        self.assertEqual(section["repos"][1]["verdict"], "off")
        json.dumps(section)


if __name__ == "__main__":
    unittest.main()
