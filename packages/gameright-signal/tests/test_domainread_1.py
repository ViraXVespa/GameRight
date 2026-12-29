from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402


class DomainReadShapeTests(unittest.TestCase):
    """The statement inventory, no server: the layer
    this build stands is the design's settled form —
    views and materialized views over the domain
    tables, and nothing that reads a journal or a
    projection."""

    def test_panels_are_the_composed_set(self):
        self.assertEqual(
            set(domainread.PANEL_NAMES),
            {
                "workers", "issues", "groupings", "chains", "doors", "orders",
                "pull_requests",
                "triggers", "flag_stops", "work_records",
                "resource_entries", "worktree_entries", "figures",
                "relations", "state", "conditions", "corrections",
                "relay_entries", "wake_entries", "surface_observations",
                "worker_movements",
            },
        )

    def test_no_statement_reads_a_journal_or_projection(self):
        whole = "\n".join(domainread.READ_STATEMENTS).lower()
        for absent in ("from events", "journal", "standing_claims",
                       "standing_desks", "typed_"):
            self.assertNotIn(absent, whole)

    def test_no_statement_builds_a_figure_or_claims_table(self):
        whole = "\n".join(domainread.READ_STATEMENTS)
        for absent in ("figure_hits", "CREATE TABLE IF NOT EXISTS claims",
                       "CREATE TABLE IF NOT EXISTS desks"):
            self.assertNotIn(absent, whole)

    def test_every_composed_table_stands_notified(self):
        self.assertEqual(
            set(domainread.NOTIFIED_TABLES),
            {
                "repositories", "workers", "issues", "issue_labels",
                "pull_requests", "assignments", "chains", "chain_legs",
                "chain_joints", "resource_queue",
                "worktree_queue", "work_records", "triggers",
                "trigger_fires", "flag_stops", "sanitized_texts",
                "deliveries", "reconciler_corrections",
                "relay_entries", "wake_entries",
                "surface_observations", "pushes",
            },
        )
