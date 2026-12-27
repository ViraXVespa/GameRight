from changeloglandingkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import changelogland as land_mod
from gameright.core import cli
from changeloglandingkit import MINOR, PATCH, PATCH_SHIP, add_entry, changeset, entry, git, make_git_repo


class WorkingNameTests(unittest.TestCase):
    def test_working_name_parses_unlabelled(self):
        parsed = entry("next-my-change.md", PATCH)
        self.assertIsNone(parsed.label)
        self.assertTrue(parsed.unlabelled)
        self.assertEqual(parsed.slug, "my-change")
        self.assertEqual(parsed.bump, "patch")

    def test_bad_name_refusal_names_both_forms(self):
        with self.assertRaises(cl.EntryError) as caught:
            entry("my-change.md", PATCH)
        self.assertIn("next-<slug>.md", str(caught.exception))

    def test_working_name_is_an_entry_in_a_pooled_pool(self):
        # Since issue #2128 the working name is every mode's
        # form: a pooled pool loads it as an entry, as a
        # sequential pool does — it used to come back as a
        # problem naming the pooled mode, the refusal that
        # priced the card.
        with tempfile.TemporaryDirectory() as tmp:
            unreleased = Path(tmp)
            (unreleased / "next-a.md").write_text(PATCH, encoding="utf-8")
            entries, problems = cl.load_entries(unreleased, "pooled")
            self.assertEqual(len(entries), 1)
            self.assertEqual(problems, [])
            entries, problems = cl.load_entries(unreleased, "sequential")
            self.assertEqual(len(entries), 1)
            self.assertEqual(problems, [])

    def test_working_entries_move_no_chain_end(self):
        pool = [entry("0.1.1-a.md", PATCH), entry("next-b.md", PATCH)]
        self.assertEqual(cl.sequential_version(pool), cl.Version(0, 1, 1))
        self.assertIsNone(cl.sequential_version([entry("next-b.md", PATCH)]))
        self.assertEqual(
            cl.derive_version(cl.Version(0, 1, 0), pool, "sequential"),
            cl.Version(0, 1, 1),
        )


class PlanTests(unittest.TestCase):
    def test_assigns_the_chain_next_step(self):
        plan = land_mod.plan_landing(
            cl.Version(0, 1, 0), [], [entry("next-a.md", PATCH)]
        )
        self.assertEqual(plan.problems, [])
        self.assertEqual(len(plan.steps), 1)
        step = plan.steps[0]
        self.assertEqual((step.kind, step.new_name), ("assign", "0.1.1-a.md"))

    def test_corrects_a_taken_claim(self):
        standing = entry("0.1.1-y.md", PATCH)
        claimed = entry("0.1.1-x.md", PATCH)
        plan = land_mod.plan_landing(cl.Version(0, 1, 0), [standing], [claimed])
        self.assertEqual(len(plan.steps), 1)
        self.assertEqual(plan.steps[0].kind, "correct")
        self.assertEqual(plan.steps[0].new_name, "0.1.2-x.md")

    def test_a_standing_claim_is_no_step(self):
        claimed = entry("0.1.1-x.md", PATCH)
        plan = land_mod.plan_landing(cl.Version(0, 1, 0), [], [claimed])
        self.assertEqual(plan.steps, [])
        self.assertEqual(plan.standing, 1)

    def test_two_working_entries_chain_off_each_other(self):
        plan = land_mod.plan_landing(
            cl.Version(0, 1, 0),
            [],
            [entry("next-a.md", PATCH), entry("next-b.md", MINOR)],
        )
        self.assertEqual(
            [step.new_name for step in plan.steps], ["0.1.1-a.md", "0.2.0-b.md"]
        )

    def test_a_landing_name_already_pending_is_a_problem(self):
        standing = entry("0.1.2-foo.md", PATCH)
        reset_entry = entry(
            "next-foo.md", "bump: patch\nship: no\nkind: changed\nreset: 0.1.2\n\nRestart.\n"
        )
        plan = land_mod.plan_landing(cl.Version(0, 1, 0), [standing], [reset_entry])
        self.assertEqual(plan.steps, [])
        self.assertTrue(any("already pending" in p for p in plan.problems))


class CheckTests(unittest.TestCase):
    def test_working_entry_is_judged_by_its_position_to_be(self):
        new = entry("next-a.md", PATCH)
        verdict = cl.check_changeset(
            changeset(touched=[new], added_names={new.name}, pending=[new])
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.positions, {"next-a.md": cl.Version(0, 1, 1)})

    def test_position_to_be_chains_from_the_base_pool(self):
        standing = entry("0.2.0-a.md", MINOR)
        new = entry("next-b.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[standing, new],
                base_pending=[standing],
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.positions, {"next-b.md": cl.Version(0, 2, 1)})

    def test_working_entry_is_judged_by_its_derived_position_in_pooled(self):
        # The pooled judgment is the derivation's, not the
        # chain's (issue #2128): with a labelled patch standing
        # at 0.1.1, a patch entry's sequential position-to-be
        # would be the chain step 0.1.2, but the pool derives
        # 0.1.1 — the base raised by the largest standing bump —
        # and that is the position the verdict records.
        standing = entry("0.1.1-a.md", PATCH)
        new = entry("next-b.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                derivation="pooled",
                touched=[new],
                added_names={new.name},
                pending=[standing, new],
                base_pending=[standing],
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.positions, {"next-b.md": cl.Version(0, 1, 1)})

    def test_a_release_consuming_a_working_entry_is_refused(self):
        working = entry("next-a.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                removed=[working],
                changelog_changed=True,
                new_versions=[cl.Version(0, 1, 1), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 1, 1),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("no number to release as" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_a_release_leaving_a_working_entry_pending_is_refused(self):
        consumed = entry("0.1.1-a.md", PATCH)
        working = entry("next-b.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                removed=[consumed],
                changelog_changed=True,
                pending=[working],
                new_versions=[cl.Version(0, 1, 1), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 1, 1),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("merged without it" in p for p in verdict.problems),
            verdict.problems,
        )


class HandlerTests(unittest.TestCase):
    def _land(self, root: Path, *extra: str) -> tuple[int, str]:
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", "land", "--root", str(root), *extra], stream=stream
        )
        return code, stream.getvalue()

    def test_land_requires_a_base_ref(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            code, out = self._land(root)
            self.assertEqual(code, 1)
            self.assertIn("RESULT FAIL", out)
            self.assertIn("--base-ref", out)

    def test_land_via_cli_assigns_and_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "next-a.md", PATCH_SHIP, "change")
            code, out = self._land(root, "--base-ref", "main")
            self.assertEqual(code, 0, out)
            self.assertIn("assign: next-a.md -> 0.1.1-a.md", out)
            self.assertIn("assigned=1", out)
            self.assertIn("committed=yes", out)
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.1.1-a.md").exists()
            )
