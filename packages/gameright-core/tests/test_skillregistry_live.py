"""The skill registration check over the live tree
(issue #778): the standing run.

The fixture half stands in ``test_skillregistry``; this
suite gathers the real inputs — the store and packs
through the load machinery, the coverage corpus from
``state/benchmarks/results/skills-coverage.jsonl``, the doc
from ``docs/skills.md``, and the standing version pins
from their sites (the stated forms in the sibling
suites, by extraction)
— prints the census, and fails on any failure line.
Run it directly (``python -m unittest
test_skillregistry_live``) to read the registration
verdict in one run before a measurement batch
dispatches: a pack run in which a skill failed to
register measures nothing, and the drain and bleed
numbers are only as good as the registration underneath
them.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.memberstore import (
    check_member_accounting,
    load_member_store,
)
from gameright.core.skillpacks import check_packs, check_typed_members, load_packs
from gameright.core.skillpins import extract_pins
from gameright.core.skillregistry import check_registration
from gameright.core.skills import load_store

ROOT = Path(__file__).resolve().parents[3]
SUITES = (
    "test_skills_1",
    "test_skills_2",
    "test_skills_3",
    "test_skills_4",
    "test_skills_5",
    "test_skills_guard",
    "test_skillpacks_1",
    "test_skillpacks_2",
    "test_skillpacks_3",
    "test_skills_routes",
    "test_flowstore_1",
    "test_flowstore_2",
)


def _live_inputs():
    skills, variants = load_store()
    packs = load_packs()
    check_packs(packs, skills, variants)
    # The pins are the suites' stated forms, extracted —
    # no table in a test restates the store's versions
    # (the flowstore table that stood here was a second
    # source of truth for them and is cut).
    pins = []
    here = Path(__file__).resolve().parent
    for suite in SUITES:
        pins.extend(
            extract_pins(
                (here / f"{suite}.py").read_text(encoding="utf-8"), suite
            )
        )
    corpus = (
        ROOT / "state" / "benchmarks" / "results" / "skills-coverage.jsonl"
    ).read_text(encoding="utf-8")
    doc = _skills_doc()
    return skills, variants, packs, corpus, doc, pins


def _skills_doc() -> str:
    """The skills manual: its front page, docs/skills.md, and the
    topic pages beside it under docs/skills/."""
    front = ROOT / "docs" / "skills.md"
    pages = [front] + sorted((ROOT / "docs" / "skills").glob("*.md"))
    return "\n".join(p.read_text(encoding="utf-8") for p in pages)


class LiveTypedMemberTests(unittest.TestCase):
    """The typed members' standing run (issue #1003): the
    bundled packs' typed members are bundled artefacts of
    their types, and every bundled typed artefact stands
    accounted — in a pack, or named in docs/skills.md."""

    def test_the_bundled_packs_typed_members_are_bundled(self):
        packs = load_packs()
        artefacts = load_member_store()
        check_typed_members(packs, artefacts)

    def test_the_typed_store_stands_accounted(self):
        packs = load_packs()
        artefacts = load_member_store()
        doc = _skills_doc()
        lines, failures = check_member_accounting(artefacts, packs, doc)
        print("\n" + "\n".join(lines))
        self.assertEqual(failures, [])


class LiveRegistrationTests(unittest.TestCase):

    def test_the_store_stands_registered(self):
        skills, variants, packs, corpus, doc, pins = _live_inputs()
        report = check_registration(skills, variants, packs, corpus, doc, pins)
        print("\n" + "\n".join(report.lines))
        self.assertEqual(report.failures, [])


if __name__ == "__main__":
    unittest.main()
