"""Weekly derivation, the next part: the one ordering
(issue #2129).

The merge act assigned a standing pool in filename order
while the change check's recomputation counts in landing
order, so the act committed assignments the check then
refused — and the check itself computed both orders across
its deployments (the pool assignment verdict in filename
order, the re-form in landing order). The cure states the
ordering once — landing order, through the shared
``order_by_landing`` — and computes it in the merge act,
the pool assignment verdict and the landing-head
recomputation alike; the act's own verification judges its
plan against the recomputation. The divergent specimen
throughout: zebra lands first, apple second, and filename
order would number apple first.
"""
from changelogweeklykit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import changelogland as land_mod
from gameright.core.changelog.assignment import _pool_assignment_verdict
from gameright.core.changelog.landingrenames import _landing_head_renames
from gameright.core.changelogland.merged import _verify_merged_plan
from gameright.core.changelogpool import load_entries
from changelogweeklykit import EPOCH, PATCH, STANDING, WEEK3, add_entry, changeset, entry, git, local_check, make_weekly_repo


ZEBRA = (
    "bump: patch\nship: yes\nkind: fixed\n\n"
    "The zebra entry's own prose.\n"
)
APPLE = (
    "bump: patch\nship: yes\nkind: fixed\n\n"
    "The apple entry's own prose, unlike the zebra's.\n"
)


def make_divergent_repo(root: Path) -> Path:
    """A weekly repo whose standing pool carries two landings
    in divergent order: zebra merged first, apple second —
    filename order would number apple first."""
    root = make_weekly_repo(root)
    git(root, "checkout", "-q", "-b", "zebra")
    add_entry(root, "next-zebra.md", ZEBRA, "the zebra change")
    git(root, "checkout", "-q", "main")
    git(root, "checkout", "-q", "-b", "apple")
    add_entry(root, "next-apple.md", APPLE, "the apple change")
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "zebra", "-m", "merge zebra")
    git(root, "merge", "-q", "--no-ff", "apple", "-m", "merge apple")
    return root


class MergeActOrderingTests(unittest.TestCase):
    def test_the_act_assigns_in_landing_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_divergent_repo(Path(tmp))
            outcome = land_mod.land_merged(root, today=WEEK3)
            self.assertTrue(outcome.committed)
            self.assertEqual(
                [(s.old_name, s.new_name) for s in outcome.plan.steps],
                [("next-zebra.md", "0.3.1-zebra.md"),
                 ("next-apple.md", "0.3.2-apple.md")],
            )
            code, out = local_check(root)
            self.assertEqual(code, 0, out)

    def test_the_verification_refuses_a_filename_order_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_divergent_repo(Path(tmp))
            unreleased = root / "changelog" / "unreleased"
            entries, problems = load_entries(unreleased, "weekly")
            self.assertEqual(problems, [])
            subjects = [e for e in entries if e.unlabelled]
            chain = [e for e in entries if not e.unlabelled]
            base, _source = cl.base_from(
                cl.git_tags(root),
                (root / "CHANGELOG.md").read_text(encoding="utf-8"),
            )
            planted = land_mod.LandingPlan(
                [
                    land_mod.LandingStep(
                        "next-apple.md", "0.3.1-apple.md",
                        cl.Version(0, 3, 1), "assign",
                    ),
                    land_mod.LandingStep(
                        "next-zebra.md", "0.3.2-zebra.md",
                        cl.Version(0, 3, 2), "assign",
                    ),
                ],
                0, [],
            )
            with self.assertRaises(cl.EntryError) as caught:
                _verify_merged_plan(
                    root, entries, subjects, planted, "weekly",
                    base=base, chain=chain, epoch=EPOCH, today=WEEK3,
                )
            self.assertIn("0.3.1-zebra.md", str(caught.exception))
            self.assertIn("diverges", str(caught.exception))


PRIOR = [
    ("0.1.1-a.md", PATCH),
    ("0.2.1-c.md", MINOR),
    ("0.3.1-d.md", PATCH),
    ("0.3.2-e.md", PATCH),
]


SUBJECTS = [("next-zebra.md", ZEBRA), ("next-apple.md", APPLE)]


# The gather over this fixture's history: the chain landed in
# file order across weeks 1–3, then zebra, then apple — the
# subjects' landing indices are what diverge from filename
# order (zebra at 4, apple at 5, zebra numbering first).
LANDING = {
    "0.1.1-a.md": 0,
    "0.2.1-c.md": 1,
    "0.3.1-d.md": 2,
    "0.3.2-e.md": 3,
    "next-zebra.md": 4,
    "next-apple.md": 5,
}


DERIVED = {
    "0.1.1-a.md": "0.1.1-a.md",
    "0.2.1-c.md": "0.2.1-c.md",
    "0.3.1-d.md": "0.3.1-d.md",
    "0.3.2-e.md": "0.3.2-e.md",
    "next-zebra.md": "0.3.3-zebra.md",
    "next-apple.md": "0.3.4-apple.md",
}


def _assignment(assigned: dict[str, str]) -> cl.ChangeSet:
    """The merge act's assignment over the standing pool, in
    the names ``assigned`` carries: every removed entry
    unlabelled, entry pairs D/A only, the gather's landing
    indices and derived map standing as the history reads
    them."""
    prior = [entry(name, text) for name, text in PRIOR]
    subjects = [entry(name, text) for name, text in SUBJECTS]
    texts = dict(PRIOR + SUBJECTS)
    renamed = [entry(assigned[name], texts[name]) for name, _t in SUBJECTS]
    rel = cl.UNRELEASED_REL
    pairs: list[tuple[str, str]] = []
    for name, _text in SUBJECTS:
        pairs.append(("D", f"{rel}/{name}"))
        pairs.append(("A", f"{rel}/{assigned[name]}"))
    return changeset(
        base_ref="main",
        base_pending=[*prior, *subjects],
        base_entry_names={name for name, _t in PRIOR + SUBJECTS},
        removed=subjects,
        touched=renamed,
        added_names=set(assigned.values()),
        pending=[*prior, *renamed],
        entry_pairs=pairs,
        base_entry_texts=dict(SUBJECTS),
        pending_entry_texts={
            assigned[name]: texts[name] for name, _t in SUBJECTS
        },
        base_derived=dict(DERIVED),
        base_landing=dict(LANDING),
    )


class PoolAssignmentOrderingTests(unittest.TestCase):
    def test_the_verdict_certifies_the_landing_order_assignment(self):
        cs = _assignment(
            {"next-zebra.md": "0.3.3-zebra.md",
             "next-apple.md": "0.3.4-apple.md"}
        )
        verdict = _pool_assignment_verdict(cs)
        self.assertIsNotNone(verdict)
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.assigned, 2)
        whole = cl.check_changeset(cs)
        self.assertTrue(whole.ok, whole.problems)
        self.assertEqual(whole.mode, "assignment")

    def test_the_verdict_refuses_the_filename_order_assignment(self):
        cs = _assignment(
            {"next-zebra.md": "0.3.4-zebra.md",
             "next-apple.md": "0.3.3-apple.md"}
        )
        verdict = _pool_assignment_verdict(cs)
        self.assertIsNotNone(verdict)
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("0.3.3-zebra.md" in p for p in verdict.problems),
            verdict.problems,
        )


def _renames(assigned: dict[str, str]) -> cl.ChangeSet:
    """A landing head carrying the act's renames of the two
    standing pool entries, zebra and apple, under the names
    ``assigned`` carries, byte-exact."""
    standing = [entry(name, text) for name, text in STANDING]
    zebra = entry("next-zebra.md", ZEBRA)
    apple = entry("next-apple.md", APPLE)
    texts = {"next-zebra.md": ZEBRA, "next-apple.md": APPLE}
    renamed = [entry(assigned[name], texts[name]) for name, _t in SUBJECTS]
    return changeset(
        touched=renamed,
        added_names=set(assigned.values()),
        removed=[zebra, apple],
        base_pending=[*standing, zebra, apple],
        pending=[*standing, *renamed],
        base_entry_texts=dict(SUBJECTS),
        pending_entry_texts={
            assigned[name]: texts[name] for name, _t in SUBJECTS
        },
        # Zebra landed before apple over this fixture's base;
        # only the subjects' indices order the claim.
        base_landing={"next-zebra.md": 4, "next-apple.md": 6},
        head_contains_base=True,
    )


class LandingHeadOrderingTests(unittest.TestCase):
    def test_the_claim_holds_at_the_landing_order(self):
        cs = _renames(
            {"next-zebra.md": "0.3.1-zebra.md",
             "next-apple.md": "0.3.2-apple.md"}
        )
        claimed = _landing_head_renames(cs, [])
        self.assertIsInstance(claimed, dict)
        self.assertEqual(
            set(claimed), {"0.3.1-zebra.md", "0.3.2-apple.md"}
        )

    def test_the_claim_refuses_the_filename_order(self):
        cs = _renames(
            {"next-zebra.md": "0.3.2-zebra.md",
             "next-apple.md": "0.3.1-apple.md"}
        )
        verdict = _landing_head_renames(cs, [])
        self.assertIsInstance(verdict, cl.Verdict)
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("assigns 0.3.1-zebra.md" in p for p in verdict.problems),
            verdict.problems,
        )


if __name__ == "__main__":
    unittest.main()
