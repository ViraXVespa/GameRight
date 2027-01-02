from __future__ import annotations
from domainschemakit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainschema  # noqa: E402


class DomainSchemaShapeTests(unittest.TestCase):
    """The statement inventory, no server: the schema
    this build stands is the design's settled form —
    the questioned components and evaluations tables
    are not in it, and neither is any claims, desks,
    checks, or figure table."""

    def test_tables_are_the_settled_set(self):
        self.assertEqual(
            set(domainschema.TABLE_NAMES),
            {
                "repositories", "workers", "issues", "issue_labels",
                "issue_field_values",
                "issue_verifications", "triage_mistakes",
                "regression_records", "verification_sweeps",
                "verification_assignments",
                "pull_requests", "pull_request_files", "repo_documents",
                "assignments", "resource_queue",
                "worktree_queue", "desk_queue", "work_records",
                "routing_measures", "triggers",
                "trigger_fires", "landing_refusals", "notices",
                "flag_stops", "samples",
                "host_samples", "serve_access", "surface_enrolments",
                "sanitized_texts", "deliveries",
                "reconciler_corrections", "relay_entries",
                "wake_entries", "assignment_shadow",
                "surface_observations", "pushes",
                "schema_standings", "surfaces",
                "surface_types",
                "owner_notes", "user_interactions",
                "chains", "chain_legs", "chain_joints",
                "private_marks",
                "surface_relations",
                "desk_parents", "desk_parent_modes", "desk_opt_ins",
                "desk_exclusions", "identity_assets",
                "livestream_periods",
            },
        )

    def test_status_window_columns_stand_on_the_specs(self):
        """GR #1845: the packet's db read counts a window, so
        the issue and pull-request specs carry the moments,
        and a standing database is altered to match. The new
        tables are not history-twinned."""
        by_name = {spec["name"]: spec for spec in domainschema.TABLES}
        issue_cols = {name for name, _sql in by_name["issues"]["columns"]}
        self.assertTrue(
            {"opened_at", "closed_at", "body"} <= issue_cols
        )
        pr_cols = {
            name for name, _sql in by_name["pull_requests"]["columns"]
        }
        self.assertTrue({"opened_at", "merged_at"} <= pr_cols)
        self.assertFalse(by_name["pull_request_files"]["twin"])
        self.assertFalse(by_name["repo_documents"]["twin"])
        whole = "\n".join(domainschema.SCHEMA_STATEMENTS)
        for statement in (
            "ALTER TABLE issues ADD COLUMN IF NOT EXISTS opened_at",
            "ALTER TABLE issues ADD COLUMN IF NOT EXISTS closed_at",
            "ALTER TABLE issues ADD COLUMN IF NOT EXISTS body",
            "ALTER TABLE pull_requests ADD COLUMN IF NOT EXISTS opened_at",
            "ALTER TABLE pull_requests ADD COLUMN IF NOT EXISTS merged_at",
            "ALTER TABLE issues_history ADD COLUMN IF NOT EXISTS opened_at",
            "ALTER TABLE pull_requests_history"
            " ADD COLUMN IF NOT EXISTS merged_at",
        ):
            self.assertIn(statement, whole)

    def test_the_assignment_check_states_the_ten_letters(self):
        # GR #3057: the worker record's check admits
        # exactly the ten-letter canonical sets — the
        # pattern the envelope grammar's one statement
        # composes — in the spec's CREATE form, in the
        # guarded add, and in the tail fragment that
        # restates a standing database's check by its
        # definition; the seven-letter pattern survives
        # only as that fragment's finder.
        from gameright.signal.envelope.refusals import (
            assignment_steps_pattern,
        )

        whole = "\n".join(domainschema.SCHEMA_STATEMENTS)
        pattern = assignment_steps_pattern()
        self.assertEqual(pattern, "^D?U?C?T?A?P?E?R?I?G?$")
        self.assertIn(f"assignment_steps ~ '{pattern}'", whole)
        self.assertIn("LIKE '%^A?C?G?U?I?P?D?$%'", whole)
        self.assertEqual(
            whole.count("A?C?G?U?I?P?D?"), 1,
            "the seven-letter pattern stands only as the"
            " restatement's finder")

    def test_no_statement_builds_a_struck_or_questioned_table(self):
        whole = "\n".join(domainschema.SCHEMA_STATEMENTS)
        for absent in (
            "components", "evaluations", "claims", "desks",
            "pr_checks", "figure_hits",
        ):
            self.assertNotIn(f"CREATE TABLE IF NOT EXISTS {absent}", whole)
            self.assertNotIn(f"CREATE TABLE IF NOT EXISTS typed_{absent}", whole)

    def test_twins_stand_for_the_mutable_tables(self):
        self.assertEqual(
            set(domainschema.TWINNED),
            {"workers", "issues", "pull_requests", "assignments",
             "assignment_shadow",
             "chains", "chain_legs", "chain_joints"},
        )

    def test_the_standing_record_stands_untwinned(self):
        # GR #2048: the schema's standing record is a
        # standing record, updated in place at each
        # adoption — no twin stands beside it.
        by_name = {spec["name"]: spec for spec in domainschema.TABLES}
        self.assertFalse(by_name["schema_standings"]["twin"])

    def test_a_delivery_insert_notifies_the_domain_channel(self):
        # GR #2256: an outbox insert wakes the domain
        # channel with the stated payload. The key is
        # the desk. The acknowledgement is an update
        # and is not this trigger.
        whole = "\n".join(domainschema.SCHEMA_STATEMENTS)
        self.assertIn(
            "CREATE TRIGGER domain_delivery_notify", whole)
        self.assertIn("AFTER INSERT ON deliveries", whole)
        self.assertIn("pg_notify('gameright_domain'", whole)
        self.assertIn('"table":"deliveries"', whole)
        self.assertIn("to_json(NEW.desk)", whole)

    def test_the_fingerprint_is_the_statements_own_hash(self):
        # The fingerprint both halves of the adoption
        # read is computed from the statements
        # themselves, in standing order — deterministic
        # across calls, and sensitive to any statement's
        # change.
        import hashlib

        digest = hashlib.sha256()
        for statement in domainschema.SCHEMA_STATEMENTS:
            digest.update(statement.encode("utf-8"))
            digest.update(b"\n")
        self.assertEqual(
            domainschema.schema_fingerprint(), digest.hexdigest()
        )
        self.assertEqual(
            domainschema.schema_fingerprint(),
            domainschema.schema_fingerprint(),
        )
