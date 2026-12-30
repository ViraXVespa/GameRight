"""The standalone claims check's served-body form (issue
#2724): the flagged form as the default, the whole ledger
behind --all.

The run's Found stands whole as the machine record; these
specimens read the shaped serve (statusclaims/bodyform.py)
and the command boundary that applies it."""
import io
import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest import mock
from statusclaimskit import (
    AGENT_A,
    AGENT_B,
    NOW,
    FakeGh,
    check_tree,
    claim_body,
    comment,
    patched,
    run_check,
)
from gameright.core import definitions, statusclaims
from gameright.core.contract import Reporter
from gameright.core.contract.result import DEFAULT_MAX_BYTES, DEFAULT_MAX_LINES
from gameright.core.registry import Context, Registry
from gameright.core.statusclaims import check as check_module


def release_body(agent=AGENT_A, date="2026-01-16"):
    return f"/release\nAgent: {agent}\nDate: {date}\n"


def divergent_gh():
    """A planted population carrying every flagged class:
    standing claims on both boards, a lapsed claim, a
    released claim, and a malformed claim attempt."""
    return FakeGh(
        comments={
            "acme/widgets": [
                {
                    "number": 5,
                    "comments": [
                        comment(claim_body(AGENT_A),
                                "2026-01-16T11:00:00Z"),
                    ],
                },
                {
                    "number": 6,
                    "comments": [
                        comment(claim_body(AGENT_A),
                                "2026-01-16T11:30:00Z"),
                    ],
                },
                {
                    "number": 7,
                    "comments": [
                        comment(claim_body(AGENT_B),
                                "2026-01-10T12:00:00Z"),
                    ],
                },
                {
                    "number": 8,
                    "comments": [
                        comment(claim_body(AGENT_A),
                                "2026-01-16T10:00:00Z"),
                        comment(release_body(AGENT_A),
                                "2026-01-16T11:00:00Z"),
                    ],
                },
                {
                    "number": 9,
                    "comments": [
                        comment("/claim\nAgent: " + AGENT_A + "\n",
                                "2026-01-16T11:00:00Z"),
                    ],
                },
            ],
            "acme/gadgets": [
                {
                    "number": 3,
                    "comments": [
                        comment(claim_body(AGENT_A),
                                "2026-01-16T11:15:00Z"),
                    ],
                },
                {
                    "number": 4,
                    "comments": [
                        comment(claim_body(AGENT_B),
                                "2026-01-16T11:45:00Z"),
                    ],
                },
            ],
        }
    )


class _FixedDatetime(datetime):
    """The check module's clock, pinned to the kit's NOW so a
    serve and a kit run read the same moment."""

    @classmethod
    def now(cls, tz=None):
        return NOW


def serve(root, gh, *, all_form=False, config=None):
    """The command boundary's serve: the handler's status,
    its fields, and the body the Reporter collected."""
    registry = Registry()
    definitions.register(registry)
    command = registry.get("status", "claims-check")
    args = SimpleNamespace(
        root=str(root), requester="hub", repo=None, all=all_form
    )
    reporter = Reporter(io.StringIO())
    ctx = Context(command, args, reporter, registry)
    gh_patch, path_patch, pypi_patch = patched(gh)
    clock_patch = mock.patch.object(
        check_module, "datetime", _FixedDatetime
    )
    with gh_patch, path_patch, pypi_patch, clock_patch:
        status, fields = statusclaims.claims_check(ctx)
    return status, fields, reporter.buffered


class FlaggedFormTests(unittest.TestCase):
    def setUp(self):
        self._tmp, self.root = check_tree()
        self.addCleanup(self._tmp.cleanup)

    def test_the_default_serve_is_the_flagged_form(self):
        _status, _fields, lines = serve(self.root, divergent_gh())
        text = "\n".join(lines)
        # The live claims stand as per-repo counts.
        self.assertIn(
            "widgets: 2 live claim(s) stand on the board.", lines
        )
        self.assertIn(
            "gadgets: 2 live claim(s) stand on the board.", lines
        )
        # The flagged set stands in full: the lapsed, released
        # and malformed claims are each named.
        self.assertIn("has lapsed", text)
        self.assertIn("was released", text)
        self.assertIn("does not parse", text)
        # No ledger line stands: no claim is enumerated.
        self.assertNotIn("held by", text)
        self.assertNotIn("also claimed live by", text)

    def test_the_flagged_form_reads_whole_inside_the_budget(self):
        # The card's acceptance specimen: on a divergent
        # population the flagged form reads whole inside the
        # stdout budget (the contract's own constants), no
        # store round-trip.
        _status, _fields, lines = serve(self.root, divergent_gh())
        body = "\n".join(lines)
        self.assertLessEqual(len(lines), DEFAULT_MAX_LINES)
        self.assertLessEqual(len(body), DEFAULT_MAX_BYTES)

    def test_all_serves_the_runs_lines_exactly(self):
        found, _section = run_check(self.root, divergent_gh())
        _status, _fields, lines = serve(
            self.root, divergent_gh(), all_form=True
        )
        self.assertEqual(lines, found.lines)

    def test_fields_stand_between_the_two_forms(self):
        _s1, default_fields, _l1 = serve(self.root, divergent_gh())
        _s2, all_fields, _l2 = serve(
            self.root, divergent_gh(), all_form=True
        )
        self.assertEqual(default_fields, all_fields)

    def test_the_api_found_stands_whole(self):
        found, _section = run_check(self.root, divergent_gh())
        text = "\n".join(found.lines)
        self.assertIn("held by", text)
        self.assertEqual(found.fields["claims"], 6)
        self.assertEqual(found.fields["malformed"], 1)

    def test_a_clean_population_serves_counts_and_the_clean_line(self):
        gh = FakeGh(
            comments={
                "acme/widgets": [
                    {
                        "number": 5,
                        "comments": [
                            comment(claim_body(),
                                    "2026-01-16T11:00:00Z"),
                        ],
                    }
                ]
            }
        )
        status, _fields, lines = serve(self.root, gh)
        self.assertEqual(status, "PASS")
        self.assertIn(
            "widgets: 1 live claim(s) stand on the board.", lines
        )
        self.assertIn(
            "gadgets: 0 live claim(s) stand on the board.", lines
        )
        self.assertTrue(
            any("the ledger is clean" in line for line in lines)
        )
        body = "\n".join(lines)
        self.assertLessEqual(len(lines), DEFAULT_MAX_LINES)
        self.assertLessEqual(len(body), DEFAULT_MAX_BYTES)

    def test_a_refusal_stands_as_composed(self):
        tmp, root = check_tree(config="mode: rolling\n")
        self.addCleanup(tmp.cleanup)
        found, _section = run_check(root, FakeGh())
        status, fields, lines = serve(root, FakeGh())
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-repos")
        self.assertEqual(lines, found.lines)


if __name__ == "__main__":
    unittest.main()
