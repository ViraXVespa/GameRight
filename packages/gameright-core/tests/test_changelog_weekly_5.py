"""Weekly derivation, part 5: the pool assignment on a weekly
repo (issue #2120).

The merge act's own output — a standing pool's working entries
renamed to the counts the landing planner assigns — was
unreachable by its verdict on a weekly repo: the re-form judge
claimed the assignment's outline first (its recomputation names
every standing labelled entry the assignment does not rename),
and the assignment's own recomputation never received the
epoch, so it raised instead of judging. The specimens stand in
DepthDriver PR #2943's shape, at this fixture's scale: a weekly
pool whose week-3 chain stands at two counts, three working
entries merged without their landing steps, and a base history
whose derived names shift the standing counts — the ground the
re-form refused the real assignment on.
"""
from changelogweeklykit import *  # noqa: F401,F403
import unittest
from gameright.core import changelog as cl
from gameright.core.changelog.assignment import _pool_assignment_verdict
from changelogweeklykit import MINOR, PATCH, changeset, entry


PRIOR = [
    ("0.1.1-a.md", PATCH),
    ("0.2.1-c.md", MINOR),
    ("0.3.1-d.md", PATCH),
    ("0.3.2-e.md", PATCH),
]


SUBJECTS = [
    ("next-f.md", PATCH),
    ("next-g.md", PATCH),
    ("next-h.md", MINOR),
]


ASSIGNED = {
    "next-f.md": "0.3.3-f.md",
    "next-g.md": "0.3.4-g.md",
    "next-h.md": "0.3.5-h.md",
}


# The re-form's recomputation over the base's history: the
# working entries' landings interleave the week's, so the
# standing labelled entries' derived names shift off their
# standing counts — a whole-pool derivation, beside the
# assignment's chain continuation over the same pool.
DERIVED = {
    "0.1.1-a.md": "0.1.1-a.md",
    "0.2.1-c.md": "0.2.1-c.md",
    "0.3.1-d.md": "0.3.2-d.md",
    "0.3.2-e.md": "0.3.4-e.md",
    "next-f.md": "0.3.1-f.md",
    "next-g.md": "0.3.3-g.md",
    "next-h.md": "0.3.5-h.md",
}


def _assignment(**overrides) -> cl.ChangeSet:
    """The specimen's gathered change set: the merge act's
    assignment over the standing pool — every removed entry
    unlabelled, entry pairs D/A only, the base's derived map
    gathered, no other path touched."""
    prior = [entry(name, text) for name, text in PRIOR]
    subjects = [entry(name, text) for name, text in SUBJECTS]
    texts = dict(PRIOR + SUBJECTS)
    assigned = [
        entry(ASSIGNED[name], texts[name]) for name, _text in SUBJECTS
    ]
    rel = cl.UNRELEASED_REL
    pairs: list[tuple[str, str]] = []
    for name, _text in SUBJECTS:
        pairs.append(("D", f"{rel}/{name}"))
        pairs.append(("A", f"{rel}/{ASSIGNED[name]}"))
    cs = changeset(
        base_ref="main",
        base_pending=[*prior, *subjects],
        base_entry_names={name for name, _t in PRIOR + SUBJECTS},
        removed=subjects,
        touched=assigned,
        added_names=set(ASSIGNED.values()),
        pending=[*prior, *assigned],
        entry_pairs=pairs,
        base_entry_texts=dict(SUBJECTS),
        pending_entry_texts={
            ASSIGNED[name]: texts[name] for name, _t in SUBJECTS
        },
        base_derived=dict(DERIVED),
    )
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


class WeeklyPoolAssignmentTests(unittest.TestCase):
    def test_the_assignment_is_judged_and_certifies(self):
        verdict = cl.check_changeset(_assignment())
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "assignment")
        self.assertEqual(verdict.assigned, 3)
        # The re-form never speaks for the set: no problem it
        # names carries its words.
        self.assertFalse(
            any("re-form" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_the_verdict_recomputes_under_the_weekly_derivation(self):
        # Direct call, the card's defect 2: the recomputation
        # receives the gathered epoch and date and judges,
        # where it raised EntryError before the cure.
        verdict = _pool_assignment_verdict(_assignment())
        self.assertIsNotNone(verdict)
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.assigned, 3)

    def test_a_wrong_assignment_name_is_refused_in_its_own_words(self):
        rel = cl.UNRELEASED_REL
        pairs: list[tuple[str, str]] = []
        for name, _text in SUBJECTS:
            target = "0.3.9-g.md" if name == "next-g.md" else ASSIGNED[name]
            pairs.append(("D", f"{rel}/{name}"))
            pairs.append(("A", f"{rel}/{target}"))
        texts = dict(PRIOR + SUBJECTS)
        verdict = cl.check_changeset(
            _assignment(
                touched=[
                    entry(
                        "0.3.9-g.md" if name == "next-g.md" else ASSIGNED[name],
                        texts[name],
                    )
                    for name, _t in SUBJECTS
                ],
                added_names={"0.3.3-f.md", "0.3.9-g.md", "0.3.5-h.md"},
                entry_pairs=pairs,
                pending_entry_texts={
                    "0.3.3-f.md": texts["next-f.md"],
                    "0.3.9-g.md": texts["next-g.md"],
                    "0.3.5-h.md": texts["next-h.md"],
                },
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "assignment")
        self.assertTrue(
            any("0.3.4-g.md" in p for p in verdict.problems),
            verdict.problems,
        )
        self.assertTrue(
            any("pool assignment" in p for p in verdict.problems),
            verdict.problems,
        )
        self.assertFalse(
            any("re-form" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_no_epoch_gathered_stands_the_verdict_down(self):
        # A weekly set with no epoch to recompute against is
        # outside the verdict's outline: it stands down (None)
        # and the check speaks its standing refusals — neither
        # path raises.
        cs = _assignment(epoch=None)
        self.assertIsNone(_pool_assignment_verdict(cs))
        verdict = cl.check_changeset(cs)
        self.assertFalse(verdict.ok)


if __name__ == "__main__":
    unittest.main()
