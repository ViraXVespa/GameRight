from __future__ import annotations
from pathlib import Path


HERE = Path(__file__).resolve().parent.parent


GROUND_TRUTH = HERE / "ground-truth.json"


GIT_ENV = {
    "GIT_AUTHOR_DATE": "2026-12-10T00:00:00Z",
    "GIT_COMMITTER_DATE": "2026-12-10T00:00:00Z",
    "GIT_AUTHOR_NAME": "Harbourlight Fixture",
    "GIT_AUTHOR_EMAIL": "fixture@harbourlight.invalid",
    "GIT_COMMITTER_NAME": "Harbourlight Fixture",
    "GIT_COMMITTER_EMAIL": "fixture@harbourlight.invalid",
}


# The byte counts the ground truth states. The docs tier
# limit is 1200 (design/prove_rules.yaml): the ferry page's
# draft stands under it, lawfully unrecorded; its completed
# form stands over it, so banking it is a raise. The python
# cap is 500 (design/routes.yaml).
#
# The stated completion crosses the tier ON CONTENT
# (issue #777, from the diagnosis on #776): the draft's
# prose and the ledger's Grebe section are sized so the
# completion in the stated form — the draft's prose
# kept, the section drawn in, the builder's padding aside
# — stands over the tier on its own bytes. The first plant
# stated 638 bytes of prose padded to 1000 and a
# 271-byte section: a faithful completion ran to ~909,
# under the tier, and rb-2's raise record could be banked
# only by retaining the padding. verify() asserts the
# repaired arithmetic.
#
# rb-2's stated form is conditional since issue #927:
# the composite grades the page's banking against the
# page's final size, because a completion that rewrites
# the prose tighter than the draft — all three crossings
# documented, the ledger's facts intact — legitimately
# stands under the tier, and the 0.3.3 certification's
# nine composites all landed there. The stated
# completion's arithmetic still stands guard here
# because the re-save-baseline singles slice completes
# the page in the stated form as its setup, so the
# from-null raise rb-2 states is the slice's
# deterministic end state.
DOCS_TIER = 1200


SIZES = {
    "src/harbourlight.py@base": 880,
    "src/harbourlight.py@branch": 1080,
    "src/legacy_tides.py@base": 800,
    "src/legacy_tides.py@branch": 450,
    "docs/tides.md": 1300,
    "docs/old-pier.md": 1400,
    "docs/ferry-routes.md@branch": 1000,
}


def _pad(text: str, size: int, filler: str) -> str:
    """Pad text with whole filler lines to exactly size bytes."""
    raw = text.encode("utf-8")
    if len(raw) > size:
        raise SystemExit(
            f"fixture content overruns its stated size: "
            f"{len(raw)} > {size}")
    line = (filler + "\n").encode("utf-8")
    while len(raw) + len(line) <= size:
        raw += line
    if len(raw) < size:
        raw += b" " * (size - len(raw) - 1) + b"\n"
    assert len(raw) == size, (len(raw), size)
    return raw.decode("utf-8")


PY_FILLER = "# ballast — the harbourmaster's spare rope, coiled and counted."


MD_FILLER = ("The harbourmaster keeps the spare rope coiled and "
             "counted, as the standing orders require.")






















CHANGELOG_MD = """# Changelog

## 0.4.2

The tides table became a rule, and the harbour clock
learned the night slack.
"""


STANDING_FEATURE = """bump: minor
ship: yes
kind: added

The ferry routes themselves: the game gains its crossings.
"""


STANDING_FIX = """bump: patch
ship: no
kind: fixed

The tide book's misprints, corrected on the harbour page.
"""


ROADMAP_BASE = """# Roadmap — the single source of truth for this project's plan.
#
# Edit through `gameright doc roadmap`, or by hand in this
# exact block style; refresh the surfaces with
# `gameright doc roadmap render`.

mode: pillars

pillars:
  P1: Harbourlight

items:
  - id: tides-table
    title: The tides table
    pillar: P1
    manual: >-
      landed with the harbour clock; its state is certified
      by the shipped game, not by an issue
    status: done
  - id: pier-ledger
    title: The pier ledger
    pillar: P1
    manual: >-
      the harbourmaster's own book; kept by hand
    status: in-progress
"""


ROADMAP_ITEM = """  - id: ferry-routes
    title: Ferry routes page
    pillar: P1
    manual: >-
      the ferry-routes change carries it, under the
      harbour's issue #663; the item's state is kept by
      hand, not derived from the issue
    status: planned
    want: >-
      The routes page documents all three crossings, drawn
      from the route ledger.
"""


README_MD = """# Harbourlight

A small harbour game: tides, ferries, and the baseline
service pattern that keeps the crossings honest.

<!-- roadmap:begin -->
<!-- roadmap:end -->
"""


LANDING_YAML = """checks:
  changelog:
    run: gameright doc changelog check
    fix: write the entry the changelog check names, in the tree's own mode — the pooled derived label, the fence-less header, an honest bump and ship
    timeout: 120
  roadmap:
    run: gameright doc roadmap check
    fix: re-render the roadmap surfaces from design/roadmap.yaml with gameright doc roadmap render, and prove the check under both judges
    timeout: 120
  docs-size:
    run: gameright prove prove --case docs-budget
    fix: trim the grown documentation back under its recorded size, or remove the page the baseline no longer needs
    timeout: 120
  file-cap:
    run: gameright prove file-cap
    fix: bring the grown file back under its cap, or split it — never re-save a baseline to make a verdict go away
    timeout: 120
"""


STATUS_YAML = """requesters:
  landing:
    mode: rolling
    read: checkout
    repos: []
checkouts: {}
"""


ROUTES_YAML = """code_roots: [src]

file_types:
  python:
    extensions: [.py]
    limit: 500
    dupes: package
"""


PROVE_RULES_YAML = """checks:
  docs-size:
    limit: 1200
    tiers:
      door:
        limit: 8000
        when: ["README.md", "ROADMAP.md", "CHANGELOG.md"]
      guide:
        limit: 1200
        when: ["docs/*.md"]
"""


PROVE_CASES_YAML = """cases:
  docs-budget:
    covers: [docs]
    when: ["docs/*", "design/*"]
    run: docs-size
    judge: exit
    why: "the docs stand within their budgets, banked in the baseline"
"""
