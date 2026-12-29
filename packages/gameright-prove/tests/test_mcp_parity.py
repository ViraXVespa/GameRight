"""mcp-parity tests (issue #1924): the four legs' specimens —
one planted omission per leg, each failing its leg by name —
and the standing check over the full install.

The leg specimens plant at the legs' input boundaries (the
served-op lists, the ACCESS table, the refusal set, the
exercise outcomes), the form the baselines judges' specimens
use: the leg's judgement is what is on trial, and the gather
over the real registry is exercised whole by the full-surface
integration tests below.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import mcp
from gameright.core.registry import GROUP_NAMES, load_registry
from gameright.prove.mcpparity import (
    NAMED_REFUSALS,
    _classification_problems,
    _dispatch_refusals,
    _exercise_problems,
    _parity_problems,
    _refusal_problems,
    mcp_parity_check,
)


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job)."""
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


class LegOneSpecimenTests(unittest.TestCase):
    """Served ≡ registry: a planted omission fails the leg by name."""

    def test_a_registered_op_missing_from_the_served_list_fails(self):
        problems = _parity_problems(
            {"gameright_status": ["packet"]},
            {"status": ["packet", "pr-verify"]},
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("status pr-verify", problems[0])
        self.assertIn("not served", problems[0])

    def test_a_served_op_with_no_registered_command_fails(self):
        problems = _parity_problems(
            {"gameright_watch": ["list", "phantom"]},
            {"watch": ["list"]},
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("phantom", problems[0])

    def test_a_group_with_no_served_root_fails(self):
        problems = _parity_problems({}, {"signal": ["tail"]})
        self.assertEqual(len(problems), 1)
        self.assertIn("no gameright_signal root", problems[0])

    def test_agreement_passes(self):
        self.assertEqual(
            _parity_problems(
                {"gameright_status": ["packet"]}, {"status": ["packet"]}
            ),
            [],
        )


class LegTwoSpecimenTests(unittest.TestCase):
    """Classification: an op with no ACCESS rule fails the leg by name."""

    def test_an_unclassified_scope_op_fails(self):
        access = dict(mcp.ACCESS)
        del access["status packet"]
        problems = _classification_problems(["status packet"], access)
        self.assertEqual(len(problems), 1)
        self.assertIn("status packet", problems[0])
        self.assertIn("no ACCESS rule", problems[0])

    def test_classified_ops_pass(self):
        self.assertEqual(
            _classification_problems(["status packet"], mcp.ACCESS), []
        )


class LegThreeSpecimenTests(unittest.TestCase):
    """The refusal set: a planted refusal, and a vanished one, fail by name."""

    def test_an_unnamed_hard_refusal_fails(self):
        found = set(NAMED_REFUSALS) | {"signal serve"}
        problems = _refusal_problems(found, NAMED_REFUSALS)
        self.assertEqual(len(problems), 1)
        self.assertIn("signal serve", problems[0])

    def test_a_named_refusal_dispatch_no_longer_carries_fails(self):
        found = set(NAMED_REFUSALS) - {"doc mcp"}
        problems = _refusal_problems(found, NAMED_REFUSALS)
        self.assertEqual(len(problems), 1)
        self.assertIn("doc mcp", problems[0])

    def test_the_standing_dispatch_set_is_the_named_set(self):
        self.assertEqual(_dispatch_refusals(), set(NAMED_REFUSALS))


class LegFourSpecimenTests(unittest.TestCase):
    """Exercise: a planted exercise failure fails the leg by name;
    the standing answer forms (contract, params, refused,
    plain-refusal) do not."""

    def test_a_protocol_answer_from_a_read_op_fails(self):
        outcomes = {
            "status orient": ("contract", ""),
            "signal census": (
                "error",
                "a read op answered a protocol error -32602: bad arguments",
            ),
        }
        problems = _exercise_problems(outcomes)
        self.assertEqual(len(problems), 1)
        self.assertIn("signal census", problems[0])

    def test_an_unrefused_write_op_fails(self):
        outcomes = {
            "watch register": (
                "error",
                "a write-class call was not refused by the read-only server",
            )
        }
        problems = _exercise_problems(outcomes)
        self.assertEqual(len(problems), 1)
        self.assertIn("watch register", problems[0])

    def test_the_standing_answer_forms_pass(self):
        outcomes = {
            "status orient": ("contract", ""),
            "signal surface": ("params", ""),
            "signal serve": ("refused", ""),
            "signal census": ("plain-refusal", "name a deployment ..."),
        }
        self.assertEqual(_exercise_problems(outcomes), [])


@requires_full_surface
class StandingCheckTests(unittest.TestCase):
    """The check over this install's real registry: green, over
    the three scope roots. The op count is derived from the
    registry the test loads, never a hard-coded census: the
    design record's census was 82 at authoring, and GR #1926's
    assignment-record op — the design's own no-exception case —
    is the first increment the derived form absorbs. The
    plain-refusal pin is the journal family's absence from the
    set, not an exact census: the family stood in the set
    while its commands resolved through the one journal
    helper, and GR #2212 retired the family and the helper
    together, so the set stands empty on this install. Which
    ops join the set is the caller's environment (an op
    reading a packaged or discovered configuration — signal
    queue-resources — refuses where that configuration does
    not stand), so the set is pinned by its ground, never by
    a count of one machine's surroundings.

    The two direct tests below read disjoint slices of the
    one Found, so the class derives it once, through
    ``_standing``: the check is read-only by construction
    (its exercise server is a read-only server) and the
    registry does not change inside one process, so a second
    derivation would re-derive the identical Found at the
    full exercise price (GR #2704). The through-the-root
    test keeps its own server and dispatch: the dispatch is
    the act it judges, and the check inside it is that op's
    own work."""

    _standing_pair = None

    @classmethod
    def _standing(cls):
        """The (registry, Found) pair the direct tests read,
        derived once for the class."""
        if cls._standing_pair is None:
            registry = load_registry()
            cls._standing_pair = (registry, mcp_parity_check(registry))
        return cls._standing_pair

    def test_the_check_passes_on_the_standing_registry(self):
        registry, found = self._standing()
        self.assertEqual(found.status, "PASS", "\n".join(found.lines))
        scope = [
            c for c in registry.commands()
            if c.group in ("status", "signal", "watch")
        ]
        self.assertEqual(found.fields["ops"], len(scope))
        self.assertEqual(found.fields["roots"], 3)

    def test_the_journal_family_stands_nowhere_in_the_plain_refusal_set(self):
        registry, found = self._standing()
        refused = {
            line.split("\t", 1)[1].split(":", 1)[0]
            for line in found.lines
            if line.startswith("plain-refusal\t")
        }
        family = {
            "signal figcheck",
            "signal gpu-account",
            "signal handover",
            "signal merge-regen",
            "signal metrics",
            "signal queue-monitor",
            "signal staffing",
            "signal tail",
        }
        registered = {c.id for c in registry.commands()}
        # The family is retired whole (GR #2212): no member
        # stands in the registry, and none stands in the
        # plain-refusal set its journal helper once filled.
        self.assertFalse(family & registered, family & registered)
        self.assertFalse(family & refused, family & refused)
        self.assertTrue(
            all(op.startswith("signal ") for op in refused), refused
        )

    def test_the_op_serves_through_the_mcp_root(self):
        # The command's own MCP form, dispatched as a caller
        # dispatches it: the prove root's mcp-parity op answers
        # with the check's PASS.
        import json

        server = mcp.Server(load_registry())
        line = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "gameright_prove",
                    "arguments": {"op": "mcp-parity"},
                },
            }
        )
        reply = json.loads(server.handle(line) or "{}")
        content = reply["result"]["content"][0]["text"]
        self.assertIn("RESULT PASS", content)
        scope = [
            c for c in server.registry.commands()
            if c.group in ("status", "signal", "watch")
        ]
        self.assertIn(f"ops={len(scope)}", content)


class StandingDerivationTests(unittest.TestCase):
    """The two direct standing tests share one derivation of
    the check (GR #2704): counted against a stand-in check —
    which builds its Found from the registry it is handed,
    carrying the scope count the first test derives and no
    plain-refusal lines for the second — running the pair of
    test methods calls the check once. Against the module as
    it stood, where each direct test derived its own check,
    the count reads two and this specimen fails."""

    def test_the_two_direct_tests_share_one_derivation(self):
        from gameright.core.found import Found

        calls = []
        real = mcp_parity_check

        def stand_in(registry=None):
            calls.append(1)
            scope = [
                c for c in registry.commands()
                if c.group in ("status", "signal", "watch")
            ]
            return Found(
                lines=[],
                status="PASS",
                fields={"ops": len(scope), "roots": 3, "problems": 0},
            )

        StandingCheckTests._standing_pair = None
        globals()["mcp_parity_check"] = stand_in
        try:
            StandingCheckTests(
                "test_the_check_passes_on_the_standing_registry"
            ).test_the_check_passes_on_the_standing_registry()
            StandingCheckTests(
                "test_the_journal_family_stands_nowhere_in_the_plain_refusal_set"
            ).test_the_journal_family_stands_nowhere_in_the_plain_refusal_set()
        finally:
            globals()["mcp_parity_check"] = real
            StandingCheckTests._standing_pair = None
        self.assertEqual(len(calls), 1)


class PartialInstallTests(unittest.TestCase):
    """A registry carrying no scope root: the check examined
    nothing and answers INFO, never a vacuous pass."""

    def test_no_scope_root_is_info(self):
        from gameright.core.registry import Registry

        found = mcp_parity_check(Registry())
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["ops"], 0)


if __name__ == "__main__":
    unittest.main()
