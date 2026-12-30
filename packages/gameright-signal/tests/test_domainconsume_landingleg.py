from __future__ import annotations
"""DD #3131: the landing consumer's post-merge leg.

The leg's seam specimens, over a unit double of the
consumer (the cycle's database form stands in the
Postgres suites): with no checkout root the leg
stands down by name, once per repo per process;
with a root, each repo's merged tree is read at its
base tip — an unmoved tip is not re-read, an
assignment is recorded on the cycle's result, and a
refusal is recorded unmarked, retried on the tree's
next movement.
"""
import unittest

from gameright.signal.domainconsume.landing import LandingConsumer
from gameright.signal.domainconsume.results import LandingResult

REPO = "ViraXVespa/DepthDriver"


def _consumer(*, checkout_root=None, ground=None, assign=None):
    consumer = LandingConsumer.__new__(LandingConsumer)
    consumer.checkout_root = checkout_root
    consumer._ground_fn = ground
    consumer._assign_fn = assign
    consumer._leg_ground = {}
    consumer._leg_down = set()
    consumer.gameright = "gameright"
    return consumer


class PostMergeLegTests(unittest.TestCase):
    def test_no_root_stands_down_by_name_once(self):
        consumer = _consumer()
        result = LandingResult()
        consumer._assign_repo(result, REPO)
        consumer._assign_repo(result, REPO)
        self.assertEqual(len(result.assignment_refused), 1)
        subject, ground = result.assignment_refused[0]
        self.assertEqual(subject, REPO)
        self.assertIn("no checkout root", ground)
        self.assertEqual(result.assigned, [])

    def test_an_assignment_is_recorded_and_the_tip_marked(self):
        calls = []

        def assign(repo, base_ref, tip):
            calls.append((repo, base_ref, tip))
            return {"form": "assigned",
                    "assigned": ["0.4.1-alpha.md"],
                    "commit": "assign-sha", "ground": ""}

        consumer = _consumer(
            checkout_root="/roots",
            ground=lambda repo: ("main", "tip-1"),
            assign=assign)
        result = LandingResult()
        consumer._assign_repo(result, REPO)
        consumer._assign_repo(result, REPO)
        # The second cycle reads an unmoved tip: the
        # leg does not re-run the merge act over it.
        self.assertEqual(calls, [(REPO, "main", "tip-1")])
        self.assertEqual(len(result.assigned), 1)
        subject, text = result.assigned[0]
        self.assertEqual(subject, REPO)
        self.assertIn("0.4.1-alpha.md", text)
        self.assertIn("assign-sha", text)

    def test_a_refusal_is_unmarked_and_retried_on_movement(self):
        answers = iter([
            {"form": "refused", "assigned": [],
             "ground": "the merge act refused: a problem"},
            {"form": "none", "assigned": [], "ground": ""},
        ])
        consumer = _consumer(
            checkout_root="/roots",
            ground=lambda repo: ("main", "tip-1"),
            assign=lambda repo, base, tip: next(answers))
        result = LandingResult()
        consumer._assign_repo(result, REPO)
        self.assertEqual(len(result.assignment_refused), 1)
        self.assertIn("a problem",
                      result.assignment_refused[0][1])
        # Unmarked: the same tip is read again on the
        # next cycle, and the quiet answer marks it.
        consumer._assign_repo(result, REPO)
        self.assertEqual(len(result.assigned), 1)
        self.assertIn("no versionless entry",
                      result.assigned[0][1])

    def test_a_raising_assignment_is_recorded_not_raised(self):
        def assign(repo, base_ref, tip):
            raise RuntimeError("the checkout refused")

        consumer = _consumer(
            checkout_root="/roots",
            ground=lambda repo: ("main", "tip-1"),
            assign=assign)
        result = LandingResult()
        consumer._assign_repo(result, REPO)
        self.assertEqual(len(result.assignment_refused), 1)
        self.assertIn("could not be run",
                      result.assignment_refused[0][1])
        # Unmarked: the ground stands unread, so the
        # next cycle reads the same tip again.
        self.assertEqual(consumer._leg_ground, {})

    def test_an_unreadable_ground_is_named_not_raised(self):
        def ground(repo):
            raise RuntimeError("the read refused")

        consumer = _consumer(
            checkout_root="/roots", ground=ground,
            assign=lambda repo, base, tip: {"form": "none"})
        result = LandingResult()
        consumer._assign_repo(result, REPO)
        self.assertEqual(len(result.assignment_refused), 1)
        self.assertIn("could not be read",
                      result.assignment_refused[0][1])


class MachineryIdentityWiringTests(unittest.TestCase):
    """GR #2815, leg 2: the consumer carries the
    deployment's App configuration into the
    assignment performance — the credential standing
    in the performance's own form where the
    deployment names it, and no credential at all
    where it does not."""

    def _capture(self, consumer):
        from gameright.core.watchact import landingassign
        captured = {}
        standing = landingassign.default_assign

        def fake(repo, base_ref, tip, **kw):
            captured.update(kw)
            return {"form": "none", "assigned": [], "ground": ""}

        landingassign.default_assign = fake
        try:
            consumer._assign(REPO, "main", "tip-1")
        finally:
            landingassign.default_assign = standing
        return captured

    def test_the_app_configuration_reaches_the_performance(self):
        consumer = _consumer(checkout_root="/roots")
        consumer._app_key = "/deployment/gameright-signal-app.pem"
        consumer._app_id = "123456"
        captured = self._capture(consumer)
        credential = captured["credential"]
        self.assertEqual(str(credential.key_path),
                         "/deployment/gameright-signal-app.pem")
        self.assertEqual(credential.app_id, "123456")

    def test_no_configuration_passes_no_credential(self):
        consumer = _consumer(checkout_root="/roots")
        consumer._app_key = None
        consumer._app_id = None
        captured = self._capture(consumer)
        self.assertIsNone(captured["credential"])


if __name__ == "__main__":
    unittest.main()
