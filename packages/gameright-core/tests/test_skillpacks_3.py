from skillpackskit import *  # noqa: F401,F403
import unittest
from gameright.core.skillpackload import assemble
from gameright.core.skillpacks import (
    check_packs,
    load_packs,
    parse_pack,
)
from gameright.core.skills import SkillError, load_store, parse_skill


class BundledPackTests(unittest.TestCase):
    def test_the_bundled_packs_carry_the_membership_663_fixed(self):
        # The membership #663 fixed, reconciled at #726's
        # landing: read-roadmap-staleness left the bundled set
        # there (mechanized as `doc roadmap diagnose`), and a
        # pack names only skills the store carries.
        # Reconciled again at #728's landing:
        # triage-prove-failures left the bundled set there
        # (mechanized as `prove triage`), so the prove pack
        # names the four skills that remain.
        # Reconciled again at #1405's landing:
        # run-a-size-sweep joined the bundled set there
        # (the size sweep as a skill), so the prove pack
        # names five.
        packs = {pack.name: pack for pack in load_packs()}
        self.assertEqual(
            packs["landing"].members,
            (
                "write-changelog-entry",
                "re-save-baseline",
                "run-landing-check",
                "verify-and-merge",
            ),
        )
        self.assertEqual(
            packs["prove"].members,
            (
                "add-prove-case",
                "stand-up-prove-coverage",
                "sweep-docs-budget",
                "resolve-dupes",
                "run-a-size-sweep",
            ),
        )
        self.assertEqual(
            packs["full-flow"].members,
            (
                "flow-gather-agent",
                "flow-gather-assembly",
                "flow-understand",
                "flow-implement",
                "flow-prove",
            )
            + packs["landing"].members,
        )

    def test_the_bundled_packs_validate_against_the_store(self):
        skills, variants = load_store()
        check_packs(load_packs(), skills, variants)

    def test_every_bundled_member_loads_under_its_packs(self):
        skills, variants = load_store()
        for pack in load_packs():
            for member in pack.members:
                assembled = assemble(pack, member, skills, variants)
                base = next(s for s in skills if s.name == member)
                self.assertEqual(assembled.text, base.text)


if __name__ == "__main__":
    unittest.main()
