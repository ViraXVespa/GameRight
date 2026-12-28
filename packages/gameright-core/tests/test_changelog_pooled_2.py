from changeloglandingkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changeloglandingkit import PATCH, add_entry, changeset, check_against, entry, git, make_git_repo


class PooledCorrectionTests(unittest.TestCase):
    """The pool correction (GR #2328, census shape U2): a
    pooled entry standing under a label the derivation does
    not compute — a hand-set or stale copy — gains its judged
    form. The derivation claims it: an assignment-only set
    renaming every standing entry the derivation would rename
    (the versionless and the mislabelled) to the one derived
    version, judged against the planner's recomputation. The
    plain assignment's ground — a versionless-only set — is
    untouched, and shapes outside the correction's outline
    keep the standing refusals."""

    ALPHA = "next-alpha.md"
    STALE = "0.24.9-stale.md"
    LAWFUL = "0.24.4-lawful.md"
    ALPHA_NEW = "0.24.4-alpha.md"
    STALE_NEW = "0.24.4-stale.md"

    def _pool(self):
        return [
            entry(self.ALPHA, PATCH),
            entry(self.STALE, PATCH),
            entry(self.LAWFUL, PATCH),
        ]

    def _correction(self, **overrides) -> cl.ChangeSet:
        alpha_new = entry(self.ALPHA_NEW, PATCH)
        stale_new = entry(self.STALE_NEW, PATCH)
        lawful = entry(self.LAWFUL, PATCH)
        rel = cl.UNRELEASED_REL
        cs = changeset(
            base=cl.Version(0, 24, 3),
            base_versions=[cl.Version(0, 24, 3)],
            derivation="pooled",
            base_ref="origin/main",
            base_pending=self._pool(),
            base_entry_names={self.ALPHA, self.STALE, self.LAWFUL},
            removed=[entry(self.ALPHA, PATCH), entry(self.STALE, PATCH)],
            touched=[alpha_new, stale_new],
            added_names={self.ALPHA_NEW, self.STALE_NEW},
            pending=[lawful, alpha_new, stale_new],
            entry_pairs=[
                ("D", f"{rel}/{self.ALPHA}"),
                ("A", f"{rel}/{self.ALPHA_NEW}"),
                ("D", f"{rel}/{self.STALE}"),
                ("A", f"{rel}/{self.STALE_NEW}"),
            ],
            base_entry_texts={self.ALPHA: PATCH, self.STALE: PATCH},
            pending_entry_texts={
                self.ALPHA_NEW: PATCH, self.STALE_NEW: PATCH
            },
        )
        for key, value in overrides.items():
            setattr(cs, key, value)
        return cs

    def test_the_correction_passes(self):
        verdict = cl.check_changeset(self._correction())
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "assignment")
        self.assertEqual(verdict.assigned, 2)
        self.assertEqual(verdict.version, cl.Version(0, 24, 4))
        self.assertIsNotNone(verdict.assigned_note)
        self.assertIn("pool correction", verdict.assigned_note)

    def test_a_stale_only_correction_passes(self):
        stale_new = entry(self.STALE_NEW, PATCH)
        lawful = entry(self.LAWFUL, PATCH)
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._correction(
                base_pending=[entry(self.STALE, PATCH), lawful],
                base_entry_names={self.STALE, self.LAWFUL},
                removed=[entry(self.STALE, PATCH)],
                touched=[stale_new],
                added_names={self.STALE_NEW},
                pending=[lawful, stale_new],
                entry_pairs=[
                    ("D", f"{rel}/{self.STALE}"),
                    ("A", f"{rel}/{self.STALE_NEW}"),
                ],
                base_entry_texts={self.STALE: PATCH},
                pending_entry_texts={self.STALE_NEW: PATCH},
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.assigned, 1)

    def test_a_wrong_target_is_refused_with_the_expected_name(self):
        wrong = entry("0.24.7-stale.md", PATCH)
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._correction(
                touched=[entry(self.ALPHA_NEW, PATCH), wrong],
                added_names={self.ALPHA_NEW, "0.24.7-stale.md"},
                pending=[
                    entry(self.LAWFUL, PATCH),
                    entry(self.ALPHA_NEW, PATCH),
                    wrong,
                ],
                entry_pairs=[
                    ("D", f"{rel}/{self.ALPHA}"),
                    ("A", f"{rel}/{self.ALPHA_NEW}"),
                    ("D", f"{rel}/{self.STALE}"),
                    ("A", f"{rel}/0.24.7-stale.md"),
                ],
                pending_entry_texts={
                    self.ALPHA_NEW: PATCH, "0.24.7-stale.md": PATCH
                },
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "assignment")
        self.assertTrue(
            any(self.STALE_NEW in p for p in verdict.problems),
            verdict.problems,
        )

    def test_a_partial_correction_is_refused(self):
        stale_new = entry(self.STALE_NEW, PATCH)
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._correction(
                removed=[entry(self.STALE, PATCH)],
                touched=[stale_new],
                added_names={self.STALE_NEW},
                pending=[
                    entry(self.ALPHA, PATCH),
                    entry(self.LAWFUL, PATCH),
                    stale_new,
                ],
                entry_pairs=[
                    ("D", f"{rel}/{self.STALE}"),
                    ("A", f"{rel}/{self.STALE_NEW}"),
                ],
                base_entry_texts={self.STALE: PATCH},
                pending_entry_texts={self.STALE_NEW: PATCH},
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any(self.ALPHA in p for p in verdict.problems),
            verdict.problems,
        )

    def test_an_edited_entry_is_refused(self):
        edited = PATCH.replace("A small fix.", "A small fix, retouched.")
        verdict = cl.check_changeset(
            self._correction(
                pending_entry_texts={
                    self.ALPHA_NEW: PATCH, self.STALE_NEW: edited
                }
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any(
                "contents changed under the rename" in p
                for p in verdict.problems
            ),
            verdict.problems,
        )

    def test_a_bare_deletion_of_a_stale_entry_keeps_the_invalid_verdict(self):
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._correction(
                removed=[entry(self.STALE, PATCH)],
                touched=[],
                added_names=set(),
                pending=[entry(self.ALPHA, PATCH), entry(self.LAWFUL, PATCH)],
                entry_pairs=[("D", f"{rel}/{self.STALE}")],
                base_entry_texts={self.STALE: PATCH},
                pending_entry_texts={},
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")

    def test_an_unrelated_addition_keeps_the_invalid_verdict(self):
        other = entry("0.24.4-other.md", PATCH)
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._correction(
                removed=[entry(self.STALE, PATCH)],
                touched=[other],
                added_names={"0.24.4-other.md"},
                pending=[
                    entry(self.ALPHA, PATCH),
                    entry(self.LAWFUL, PATCH),
                    other,
                ],
                entry_pairs=[
                    ("D", f"{rel}/{self.STALE}"),
                    ("A", f"{rel}/0.24.4-other.md"),
                ],
                base_entry_texts={self.STALE: PATCH},
                pending_entry_texts={"0.24.4-other.md": PATCH},
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")

    def test_a_versionless_only_assignment_keeps_the_standing_verdict(self):
        # The plain assignment's ground, unchanged: the stale
        # entry stands untouched and is no subject; the verdict
        # is the assignment's own, with no correction note.
        alpha_new = entry(self.ALPHA_NEW, PATCH)
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._correction(
                removed=[entry(self.ALPHA, PATCH)],
                touched=[alpha_new],
                added_names={self.ALPHA_NEW},
                pending=[
                    entry(self.STALE, PATCH),
                    entry(self.LAWFUL, PATCH),
                    alpha_new,
                ],
                entry_pairs=[
                    ("D", f"{rel}/{self.ALPHA}"),
                    ("A", f"{rel}/{self.ALPHA_NEW}"),
                ],
                base_entry_texts={self.ALPHA: PATCH},
                pending_entry_texts={self.ALPHA_NEW: PATCH},
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "assignment")
        self.assertEqual(verdict.assigned, 1)
        self.assertIsNone(verdict.assigned_note)

    def test_the_correction_in_a_git_repo(self):
        # The synthetic landing: a pooled repo whose pool
        # carries a hand-set label beside a versionless entry;
        # the correction renames both to the derived version
        # (base 0.1.0, every bump a patch: 0.1.1).
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), mode="mode: pooled\n")
            add_entry(root, "0.9.9-stale.md", PATCH, "standing entry")
            add_entry(root, "next-alpha.md", PATCH, "standing entry")
            git(root, "checkout", "-q", "-b", "correction")
            git(
                root, "mv", "changelog/unreleased/0.9.9-stale.md",
                "changelog/unreleased/0.1.1-stale.md",
            )
            git(
                root, "mv", "changelog/unreleased/next-alpha.md",
                "changelog/unreleased/0.1.1-alpha.md",
            )
            git(root, "commit", "-qm", "pool correction")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "assignment")
            self.assertEqual(verdict.assigned, 2)


if __name__ == "__main__":
    unittest.main()
