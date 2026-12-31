from __future__ import annotations
import importlib
import pkgutil
import unittest
from datetime import timedelta
from gameright.signal import domainread
from gameright.signal.domainconsume import DomainReconciler
from gameright.signal.domainread import conditions_declare, conditions_sql
from gameright.signal.domainread.conditions_declare import Branch


class CompositionTests(unittest.TestCase):
    """GR #2356's specimens: the conditions view and
    the reconciler's kind sets compose at load from
    the branches' own declarations (GR #2207's
    ledger, entries 10+11) — no hand-kept
    composition line, firing tuple, or escalation
    dict stands. These specimens pin the
    derivations the consumers trust: a branch
    dropped from the composition, a kind lost from
    the firing set, or a lead-in altered would
    change what fires to main and what escalates
    to the Author, silently. Import-level: the
    composition is an import act, and its proof
    stands at the same level."""

    def test_every_declaring_module_stands_discovered(self):
        declared = []
        for info in pkgutil.iter_modules(domainread.__path__):
            module = importlib.import_module(
                f".{info.name}", domainread.__name__)
            branches = getattr(module, "BRANCHES", None)
            if branches:
                declared.extend(branches)
        self.assertEqual(
            sorted(map(id, declared)),
            sorted(map(id, conditions_sql.CONDITION_BRANCHES)))

    def test_the_view_carries_every_declared_arm_whole(self):
        # The head carries the composition's hoisted
        # shared derivations (GR #3004): the three
        # standing views the branches read between
        # them, stood as materialized passes under
        # their own names — the arms below bind the
        # passes, and the arms stand whole after it.
        prefix = ("CREATE OR REPLACE VIEW standing_conditions "
                  "(condition, \"table\", row_id, key, ground,"
                  " since) AS\n"
                  "WITH standing_worker_movements AS "
                  "MATERIALIZED (SELECT * FROM "
                  "standing_worker_movements),\n"
                  "standing_current_workers AS MATERIALIZED "
                  "(SELECT * FROM standing_current_workers),\n"
                  "standing_surface_observations AS "
                  "MATERIALIZED (SELECT * FROM "
                  "standing_surface_observations)\n")
        view = conditions_sql._CONDITIONS_VIEW
        self.assertTrue(view.startswith(prefix))
        view_arms = view[len(prefix):].split("\nUNION ALL\n")
        declared_arms = []
        for branch in conditions_sql.CONDITION_BRANCHES:
            declared_arms.extend(branch.sql.split("\nUNION ALL\n"))
        self.assertEqual(sorted(view_arms), sorted(declared_arms))

    def test_the_standing_kind_set(self):
        # census-disagreement stands nowhere in the
        # set: the condition retired with its subject,
        # the refresh census, at Step 6e (GR #2993).
        self.assertEqual(
            {branch.kind
             for branch in conditions_sql.CONDITION_BRANCHES},
            {"stale-claim", "orphaned-job", "stranded-worktree",
             "stranded-resource", "died-unexpectedly",
             "order-nonconformance", "heavy-job-overrun",
             "quiet-seat-residue",
             "unclosed-end", "wake-undisposed", "stale-course",
             "schema-unadopted", "open-course-silence",
             "stranded-take", "systemic-red", "seat-held",
             "deployment-cycle-stale", "deployment-cycle-failing",
             "consumer-connection-bound",
             "closed-without-verification",
             "delivery-unactuated",
             "trigger-never-succeeded",
             "claim-check-red", "pr-unarmed",
             "pr-green-unlanded", "pr-red-standing",
             "pr-unarmed-composition-owed",
             "consumer-down", "pr-undated",
             "worker-desk-unresolved"})

    def test_the_firing_set_composes_from_the_declarations(self):
        # census-disagreement fired from the refresh
        # census; the census retired at Step 6e
        # (GR #2993) and the kind retired with it.
        fired = {"heavy-job-overrun",
                 "quiet-seat-residue", "stale-course",
                 "open-course-silence", "systemic-red", "seat-held",
                 "deployment-cycle-stale",
                 "deployment-cycle-failing",
                 "consumer-connection-bound",
                 "closed-without-verification",
                 "delivery-unactuated",
                 "trigger-never-succeeded",
                 "claim-check-red", "pr-unarmed",
                 "pr-green-unlanded", "pr-red-standing",
                 "pr-unarmed-composition-owed",
                 "consumer-down", "pr-undated"}
        self.assertEqual(set(conditions_sql._FIRED_KINDS), fired)
        self.assertEqual(
            set(DomainReconciler._FIRING_CONDITIONS), fired)

    def test_the_corrected_kinds_stand_named(self):
        self.assertEqual(
            set(conditions_sql._CORRECTED_KINDS),
            {"stale-claim", "orphaned-job", "stranded-worktree",
             "stranded-resource", "unclosed-end"})

    def test_the_escalation_set_composes_from_the_declarations(self):
        leads = {"seat-held": timedelta(0),
                 "open-course-silence": timedelta(hours=1),
                 "systemic-red": timedelta(0)}
        self.assertEqual(conditions_sql._ESCALATING_LEADS, leads)
        self.assertEqual(
            DomainReconciler._ESCALATING_CONDITIONS, leads)

    def test_a_misdeclared_branch_refuses_the_composition(self):
        arm = "SELECT 'some-kind', 'workers', 1, 'k', 'g', now()"
        with self.assertRaises(ValueError):
            conditions_sql._compose(
                (Branch("some-kind", arm, "loud"),))
        with self.assertRaises(ValueError):
            conditions_sql._compose(
                (Branch("other-kind", arm,
                        conditions_declare.PICTURED),))
        with self.assertRaises(ValueError):
            conditions_sql._compose((
                Branch("some-kind", arm,
                       conditions_declare.PICTURED),
                Branch("some-kind", arm,
                       conditions_declare.FIRED)))


if __name__ == "__main__":
    unittest.main()
