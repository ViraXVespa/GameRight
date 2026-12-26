from changeloglabelledkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changeloglabelledkit import MINOR, PATCH, STANDING, changeset, entry, local_check, make_labelled_repo


class ModeTests(unittest.TestCase):
    def test_labelled_declaration_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_labelled_repo(Path(tmp))
            self.assertEqual(
                cl.read_mode(root / "changelog"), ("labelled", None)
            )

    def test_a_bad_mode_problem_names_all_three_shapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            changelog_dir = Path(tmp) / "changelog"
            changelog_dir.mkdir(parents=True)
            (changelog_dir / "mode").write_text(
                "mode: sideways\n", encoding="utf-8"
            )
            mode, problem = cl.read_mode(changelog_dir)
            self.assertEqual(mode, "sequential")  # the refusal's stand-in
            self.assertIsNotNone(problem)
            for shape in ("sequential", "pooled", "labelled"):
                self.assertIn(shape, problem)

    def test_working_name_is_an_entry_under_labelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            unreleased = Path(tmp)
            (unreleased / "next-a.md").write_text(PATCH, encoding="utf-8")
            entries, problems = cl.load_entries(unreleased, "labelled")
            self.assertEqual(len(entries), 1)
            self.assertEqual(problems, [])

    def test_labelled_derivation_is_the_chain_end(self):
        pool = [entry("0.2.1-a.md", PATCH), entry("0.3.0-b.md", MINOR)]
        self.assertEqual(
            cl.derive_version(cl.Version(0, 2, 0), pool, "labelled"),
            cl.Version(0, 3, 0),
        )


class InFlightCheckTests(unittest.TestCase):
    def standing(self) -> list[cl.Entry]:
        return [entry(name, text) for name, text in STANDING]

    def test_working_entry_is_judged_by_its_position_to_be(self):
        new = entry("next-new-thing.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[*self.standing(), new],
                base_pending=self.standing(),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(
            verdict.positions, {"next-new-thing.md": cl.Version(0, 3, 1)}
        )

    def test_a_provisional_label_at_its_step_is_judged_by_position(self):
        new = entry("0.3.1-new-thing.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[*self.standing(), new],
                base_pending=self.standing(),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(
            verdict.positions, {"0.3.1-new-thing.md": cl.Version(0, 3, 1)}
        )

    def test_a_provisional_label_the_chain_moved_past_still_passes(self):
        # The renumbering chain's own case: the entry was authored
        # as 0.3.1, a landing ahead of it took that step, and the
        # chain now makes 0.3.2 its position. Under the labelled
        # mode there is nothing to refuse — the label was never a
        # claim — where the sequential mode refuses the same
        # change set and names the rename the author must make.
        moved = [*self.standing(), entry("0.3.1-theirs.md", PATCH)]
        new = entry("0.3.1-new-thing.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[*moved, new],
                base_pending=moved,
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(
            verdict.positions, {"0.3.1-new-thing.md": cl.Version(0, 3, 2)}
        )
        sequential = cl.check_changeset(
            changeset(
                derivation="sequential",
                touched=[new],
                added_names={new.name},
                pending=[*moved, new],
                base_pending=moved,
            )
        )
        self.assertFalse(sequential.ok)
        self.assertTrue(
            any("0.3.2-new-thing.md" in p for p in sequential.problems),
            sequential.problems,
        )

    def test_a_provisional_label_ahead_of_its_step_still_passes(self):
        new = entry("0.9.9-new-thing.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[*self.standing(), new],
                base_pending=self.standing(),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(
            verdict.positions, {"0.9.9-new-thing.md": cl.Version(0, 3, 1)}
        )

    def test_a_standing_entry_modified_draws_no_position(self):
        standing = self.standing()
        verdict = cl.check_changeset(
            changeset(
                touched=[standing[0]],
                added_names=set(),
                pending=standing,
                base_pending=standing,
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.positions, {})


class StandingLabelTests(unittest.TestCase):
    def test_the_fixture_pool_stands_lawful(self):
        pool = [entry(name, text) for name, text in STANDING]
        self.assertEqual(cl.standing_label_problems(pool), [])

    def test_the_first_standing_label_stands_free(self):
        pool = [entry("0.9.7-a.md", PATCH), entry("0.9.8-b.md", PATCH)]
        self.assertEqual(cl.standing_label_problems(pool), [])

    def test_a_hand_mislabelled_landed_entry_fails(self):
        pool = [
            entry("0.2.1-a.md", PATCH),
            entry("0.2.2-b.md", PATCH),
            entry("0.2.9-c.md", PATCH),  # no landing assigns a skip
            entry("0.2.3-d.md", PATCH),  # the true next step stands
        ]
        problems = cl.standing_label_problems(pool)
        self.assertEqual(len(problems), 1)
        self.assertIn("0.2.9-c.md", problems[0])
        # The walk reads in label order: 0.2.3 takes its step
        # first, so the head standing before the mislabel is
        # 0.2.3 and the step it makes is 0.2.4 — and the lawful
        # 0.2.3 entry itself is named nowhere.
        self.assertIn("0.2.4-c.md", problems[0])
        self.assertNotIn("0.2.3-d.md", problems[0])

    def test_a_label_its_bump_cannot_take_fails(self):
        pool = [
            entry("0.2.1-a.md", PATCH),
            entry("0.3.0-b.md", PATCH),  # a minor's step, a patch's bump
        ]
        problems = cl.standing_label_problems(pool)
        self.assertEqual(len(problems), 1)
        self.assertIn("0.3.0-b.md", problems[0])
        self.assertIn("0.2.2-b.md", problems[0])

    def test_a_working_entry_standing_in_the_pool_fails(self):
        pool = [entry("0.2.1-a.md", PATCH), entry("next-b.md", PATCH)]
        problems = cl.standing_label_problems(pool)
        self.assertEqual(len(problems), 1)
        self.assertIn("next-b.md", problems[0])
        self.assertIn("merged without it", problems[0])

    def test_a_reset_entry_restarts_the_walk_at_its_target(self):
        restart = "bump: patch\nship: no\nkind: changed\nreset: 0.5.0\n\nA new line.\n"
        pool = [
            entry("0.2.1-a.md", PATCH),
            entry("0.5.0-r.md", restart),
            entry("0.5.1-b.md", PATCH),
        ]
        self.assertEqual(cl.standing_label_problems(pool), [])
        mismatched = [
            entry("0.2.1-a.md", PATCH),
            entry(
                "0.5.0-r.md",
                "bump: patch\nship: no\nkind: changed\nreset: 0.6.0\n\nA new line.\n",
            ),
        ]
        problems = cl.standing_label_problems(mismatched)
        self.assertEqual(len(problems), 1)
        self.assertIn("reset: 0.6.0", problems[0])

    def test_the_local_check_judges_a_landed_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_labelled_repo(Path(tmp))
            code, out = local_check(root)
            self.assertEqual(code, 0, out)
            (root / "changelog" / "unreleased" / "0.2.9-hand.md").write_text(
                PATCH, encoding="utf-8"
            )
            code, out = local_check(root)
            self.assertEqual(code, 1, out)
            self.assertIn("0.2.9-hand.md", out)
            self.assertIn("RESULT FAIL", out)
