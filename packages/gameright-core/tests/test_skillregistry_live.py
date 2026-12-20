"""The skill registration check over the live tree
(issue #778): the standing run.

The fixture half stands in ``test_skillregistry``; this
suite gathers the real inputs — the store and packs
through the load machinery, the coverage corpus from
``benchmarks/results/skills-coverage.jsonl``, the doc
from ``docs/skills.md``, and the standing version pins
from their sites (the flowstore table by import, the
stated forms in the sibling suites by extraction)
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
from gameright.core.skillpins import Pin, extract_pins
from gameright.core.skillregistry import (
    CORPUS_MEASURED,
    DOC_STANDALONE,
    PACK_MEMBER,
    check_registration,
)
from gameright.core.skills import load_skills, load_store

ROOT = Path(__file__).resolve().parents[3]
SUITES = (
    "test_skills",
    "test_skills_guard",
    "test_skillpacks",
    "test_skills_routes",
    "test_flowstore",
)


def _live_inputs():
    from test_flowstore import EXPECTED_VERSIONS

    skills, variants = load_store()
    packs = load_packs()
    check_packs(packs, skills, variants)
    pins = [
        Pin(name, version, "test_flowstore.EXPECTED_VERSIONS")
        for name, version in EXPECTED_VERSIONS.items()
    ]
    here = Path(__file__).resolve().parent
    for suite in SUITES:
        pins.extend(
            extract_pins(
                (here / f"{suite}.py").read_text(encoding="utf-8"), suite
            )
        )
    corpus = (
        ROOT / "benchmarks" / "results" / "skills-coverage.jsonl"
    ).read_text(encoding="utf-8")
    doc = (ROOT / "docs" / "skills.md").read_text(encoding="utf-8")
    return skills, variants, packs, corpus, doc, pins


# The pin inventory the extractor must find on today's
# tree, stated so an under-extraction fails loudly
# instead of silently narrowing the check: the flowstore
# table's seven, the lookup asserts (oversized-files,
# flow-prove, re-save-baseline, run-landing-check,
# review-the-diff, run-a-census,
# design-measurement-batch), the guard's carrier
# (verify-and-merge), and the listing
# and echo stated forms of oversized-files,
# flow-understand and verify-and-merge.
EXPECTED_PIN_INVENTORY = {
    "design-measurement-batch": {2},
    "flow-gather-agent": {2},
    "flow-gather-agent-terse": {2},
    "flow-gather-assembly": {3},
    "flow-implement": {2},
    "flow-prove": {3},
    "flow-understand": {3},
    "flow-understand-terse": {3},
    "oversized-files": {3},
    "re-save-baseline": {3},
    "review-the-diff": {2},
    "run-a-census": {2},
    "run-landing-check": {4},
    "verify-and-merge": {4},
}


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
        doc = (ROOT / "docs" / "skills.md").read_text(encoding="utf-8")
        lines, failures = check_member_accounting(artefacts, packs, doc)
        print("\n" + "\n".join(lines))
        self.assertEqual(failures, [])
        # Today's accounting, stated: the plugin pack
        # carries one artefact of each type, so the store
        # stands at three, all pack members.
        self.assertEqual(len(artefacts), 3)


class LiveRegistrationTests(unittest.TestCase):
    def test_the_extractor_finds_the_standing_pin_inventory(self):
        _, _, _, _, _, pins = _live_inputs()
        found: dict[str, set[int]] = {}
        for pin in pins:
            found.setdefault(pin.skill, set()).add(pin.version)
        self.assertEqual(found, EXPECTED_PIN_INVENTORY)

    def test_the_store_stands_registered(self):
        skills, variants, packs, corpus, doc, pins = _live_inputs()
        report = check_registration(skills, variants, packs, corpus, doc, pins)
        print("\n" + "\n".join(report.lines))
        self.assertEqual(report.failures, [])

    def test_the_census_states_the_whole_store(self):
        skills, variants, packs, corpus, doc, pins = _live_inputs()
        report = check_registration(skills, variants, packs, corpus, doc, pins)
        counts = {r.kind: 0 for r in report.registrations}
        for kind in (PACK_MEMBER, CORPUS_MEASURED, DOC_STANDALONE):
            counts.setdefault(kind, 0)
        for r in report.registrations:
            counts[r.kind] += 1
        self.assertEqual(len(report.registrations), len(load_skills()))
        # Today's accounting, stated: the three packs
        # carry thirteen, the corpus measures four more,
        # and three stand doc-named. A deliberate
        # change to any surface updates this stated form
        # with it — as #728's retirement of
        # triage-prove-failures did mid-flight on this
        # build (fourteen pack members when the build
        # opened; the store stands at twenty skills), and
        # as #734's reduction of author-code-map-row to
        # version 2 lapses its corpus measurement to
        # unmeasured until the corpus re-measures the
        # reduced text (five measured when this build
        # opened), and as #743's select-briefing joins
        # the doc-named standalones (three when this
        # build opened; the store stands at twenty-one
        # skills), and as #750's review-the-diff joins
        # them in turn (four when this build opened; the
        # store stands at twenty-two skills), and as
        # #751's scope-work-item joins them in its turn
        # (five when this build opened; the store
        # stands at twenty-three skills), and as #752's
        # design-measurement-batch joins them in turn
        # (six when this build opened; the store stands
        # at twenty-four skills), and as #753's
        # run-a-census joins them in its turn (seven
        # when this build opened; the store stands at
        # twenty-five skills), and as #833's
        # measurement of author-code-map-row version 2
        # moves it from the doc-named standalones to
        # the corpus-measured (eight doc-named and four
        # corpus-measured when this change opened; the
        # store stands at twenty-five skills), and as
        # #927's custody statement lapses the five
        # corpus-measured skills to unmeasured — their
        # historical measurements stand as history, but
        # their fixtures were issue-local acceptance
        # builds that never entered repo custody, so the
        # corpus cannot re-measure them until a fixture
        # built for custody stands — and they stand
        # doc-named meanwhile, in #734's lapse form (five
        # corpus-measured and seven doc-named when this
        # change opened; the store stands at twenty-five
        # skills), and as #1003's plugin pack — the first
        # pack to carry typed members — names
        # install-and-adopt, moving it from the doc-named
        # standalones to the pack members (thirteen pack
        # members and twelve doc-named when this change
        # opened; fourteen and eleven as it lands; the
        # store stands at twenty-five skills), and as
        # #1405's run-a-size-sweep joins the store as a
        # prove pack member (fourteen pack members and
        # eleven doc-named when this change opened;
        # fifteen and eleven as it lands; the store
        # stands at twenty-six skills).
        self.assertEqual(counts[PACK_MEMBER], 15)
        self.assertEqual(counts[CORPUS_MEASURED], 0)
        self.assertEqual(counts[DOC_STANDALONE], 11)
        self.assertNotIn(None, counts)


if __name__ == "__main__":
    unittest.main()
