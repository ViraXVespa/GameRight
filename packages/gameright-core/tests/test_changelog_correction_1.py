from changeloglandingkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changeloglandingkit import MINOR, PATCH, add_entry, changeset, check_against, entry, git, make_git_repo


class StandingCorrectionTests(unittest.TestCase):
    """The standing-label correction rename (GR #2328,
    census shape U3): the standing judge prescribes a rename
    for a hand-carried standing label — "Rename it to its
    step" — and until this claim every route refused the set
    carrying that cure. The claim judges the set against the
    judge's own prescription recomputed over the base pool,
    for the labelled and the sequential derivations both.
    Sets the judge does not prescribe keep the standing
    refusals, and the same-label slug renames keep their
    standing claim."""

    ALPHA = "0.2.0-alpha.md"
    BETA = "0.2.1-beta.md"
    GAMMA = "0.2.9-gamma.md"
    GAMMA_NEW = "0.2.2-gamma.md"

    def _pool(self):
        return [
            entry(self.ALPHA, MINOR),
            entry(self.BETA, PATCH),
            entry(self.GAMMA, PATCH),
        ]

    def _correction(self, **overrides) -> cl.ChangeSet:
        gamma_new = entry(self.GAMMA_NEW, PATCH)
        rel = cl.UNRELEASED_REL
        cs = changeset(
            derivation="labelled",
            base_ref="origin/main",
            base_pending=self._pool(),
            base_entry_names={self.ALPHA, self.BETA, self.GAMMA},
            removed=[entry(self.GAMMA, PATCH)],
            touched=[gamma_new],
            added_names={self.GAMMA_NEW},
            pending=[
                entry(self.ALPHA, MINOR),
                entry(self.BETA, PATCH),
                gamma_new,
            ],
            entry_pairs=[
                ("D", f"{rel}/{self.GAMMA}"),
                ("A", f"{rel}/{self.GAMMA_NEW}"),
            ],
            base_entry_texts={self.GAMMA: PATCH},
            pending_entry_texts={self.GAMMA_NEW: PATCH},
        )
        for key, value in overrides.items():
            setattr(cs, key, value)
        return cs

    def test_the_prescribed_correction_passes_labelled(self):
        verdict = cl.check_changeset(self._correction())
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "entry")

    def test_the_prescribed_correction_passes_sequential(self):
        verdict = cl.check_changeset(
            self._correction(derivation="sequential")
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "entry")

    def test_a_rename_the_judge_does_not_prescribe_stands_down(self):
        beta_new = entry("0.2.5-beta.md", PATCH)
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._correction(
                removed=[entry(self.BETA, PATCH)],
                touched=[beta_new],
                added_names={"0.2.5-beta.md"},
                pending=[
                    entry(self.ALPHA, MINOR),
                    beta_new,
                    entry(self.GAMMA, PATCH),
                ],
                entry_pairs=[
                    ("D", f"{rel}/{self.BETA}"),
                    ("A", f"{rel}/0.2.5-beta.md"),
                ],
                base_entry_texts={self.BETA: PATCH},
                pending_entry_texts={"0.2.5-beta.md": PATCH},
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")

    def test_an_edited_correction_stands_down(self):
        edited = PATCH.replace("A small fix.", "A small fix, retouched.")
        verdict = cl.check_changeset(
            self._correction(
                pending_entry_texts={self.GAMMA_NEW: edited}
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")

    def test_a_correction_joined_by_a_second_entry_stands_down(self):
        delta = entry("next-delta.md", PATCH)
        verdict = cl.check_changeset(
            self._correction(
                touched=[entry(self.GAMMA_NEW, PATCH), delta],
                added_names={self.GAMMA_NEW, "next-delta.md"},
                pending=[
                    entry(self.ALPHA, MINOR),
                    entry(self.BETA, PATCH),
                    entry(self.GAMMA_NEW, PATCH),
                    delta,
                ],
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")

    def test_the_same_label_slug_rename_keeps_its_standing_claim(self):
        delta = entry("0.2.9-delta.md", PATCH)
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._correction(
                touched=[delta],
                added_names={"0.2.9-delta.md"},
                pending=[
                    entry(self.ALPHA, MINOR),
                    entry(self.BETA, PATCH),
                    delta,
                ],
                entry_pairs=[
                    ("D", f"{rel}/{self.GAMMA}"),
                    ("A", f"{rel}/0.2.9-delta.md"),
                ],
                base_entry_texts={self.GAMMA: PATCH},
                pending_entry_texts={"0.2.9-delta.md": PATCH},
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "entry")

    def test_the_correction_in_a_git_repo(self):
        # The synthetic landing: a labelled repo whose pool
        # carries a hand-set label; the correction renames it
        # to the step the chain makes it (head 0.2.0, the
        # entry's patch bump: 0.2.1).
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), mode="mode: labelled\n")
            add_entry(root, "0.2.0-alpha.md", MINOR, "standing entry")
            add_entry(root, "0.2.9-gamma.md", PATCH, "standing entry")
            git(root, "checkout", "-q", "-b", "correction")
            git(
                root, "mv", "changelog/unreleased/0.2.9-gamma.md",
                "changelog/unreleased/0.2.1-gamma.md",
            )
            git(root, "commit", "-qm", "standing-label correction")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "entry")


if __name__ == "__main__":
    unittest.main()
