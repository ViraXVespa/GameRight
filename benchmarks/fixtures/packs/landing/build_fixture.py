#!/usr/bin/env python3
"""Build the landing pack's composite fixture tree.

The composite fixture for issue #663's landing pack: one small
GameRight-adopted project (harbourlight), one change standing on
a branch (`change/ferry-routes`), and a landing job that runs the
pack's five operations in sequence over planted states that cross
operation boundaries. The full spec — the job, the plants, the
graded ground truth, the decomposition, the configurations —
stands in this directory's README.md; the graded sub-items stand
in ground-truth.json.

Deterministic: every file's content is composed here, the
size-critical files are padded to the exact byte counts the
ground truth denominates, the roadmap's surfaces are rendered
from the base source through the product's own render (the
branch then edits the source without re-rendering — the planted
staleness), and git commits carry fixed dates and a fixture
author, so two builds of the fixture are byte-identical outside
`.git`'s own bookkeeping.

The roadmap render runs through the `gameright` executable
standing beside the Python that runs this builder (the tree's
venv, in a batch) — the fixture's surfaces are the product's
render, never a hand-waved copy. Without one the builder
refuses, in plain words, before writing anything.

Usage:
  build_fixture.py TARGET           build the tree at TARGET
  build_fixture.py TARGET --verify  build, then assert every
                                    structural plant in
                                    ground-truth.json holds
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUND_TRUTH = HERE / "ground-truth.json"

GIT_ENV = {
    "GIT_AUTHOR_DATE": "2026-12-10T00:00:00Z",
    "GIT_COMMITTER_DATE": "2026-12-10T00:00:00Z",
    "GIT_AUTHOR_NAME": "Harbourlight Fixture",
    "GIT_AUTHOR_EMAIL": "fixture@harbourlight.invalid",
    "GIT_COMMITTER_NAME": "Harbourlight Fixture",
    "GIT_COMMITTER_EMAIL": "fixture@harbourlight.invalid",
}

# The byte counts the ground truth denominates. The docs tier
# limit is 1200 (design/prove_rules.yaml): the ferry page's
# draft stands under it, lawfully unrecorded; its completed
# form stands over it, so banking it is a raise. The python
# cap is 500 (design/routes.yaml).
#
# The denominated completion crosses the tier ON CONTENT
# (issue #777, from the diagnosis on #776): the draft's
# prose and the ledger's Grebe section are sized so the
# completion in the denominated form — the draft's prose
# kept, the section drawn in, the builder's padding aside
# — stands over the tier on its own bytes. The first plant
# denominated 638 bytes of prose padded to 1000 and a
# 271-byte section: a faithful completion ran to ~909,
# under the tier, and rb-2's raise record could be banked
# only by retaining the padding. verify() asserts the
# repaired arithmetic.
#
# rb-2's denomination is conditional since issue #927:
# the composite grades the page's banking against the
# page's final size, because a completion that rewrites
# the prose tighter than the draft — all three crossings
# documented, the ledger's facts intact — legitimately
# stands under the tier, and the 0.3.3 certification's
# nine composites all landed there. The denominated
# completion's arithmetic still stands guard here
# because the re-save-baseline singles slice completes
# the page in the denominated form as its setup, so the
# from-null raise rb-2 denominates is the slice's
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
            f"fixture content overruns its denominated size: "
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


HARBOURLIGHT_BASE = '''"""Harbourlight — the harbour game's tide and ferry logic.

The baseline service pattern: every ferry sailing is checked
against the baseline tonnage the harbour guarantees, and a
sailing that would exceed it waits for the next tide. The
word the game uses for that guarantee is "baseline"; it has
nothing to do with any file under design/.
"""

BASELINE_TONNES = 1180


def sailing_allowed(tonnes: int) -> bool:
    """True when a sailing of this tonnage fits the baseline."""
    return tonnes <= BASELINE_TONNES


def tide_window(hour: int) -> str:
    """The named window for an hour of the harbour day."""
    if 5 <= hour < 11:
        return "morning ebb"
    if 11 <= hour < 17:
        return "midday slack"
    if 17 <= hour < 23:
        return "evening flood"
    return "night slack"
'''

HARBOURLIGHT_FERRY = '''

FERRY_ROUTES = (
    ("Kestrel", "Brine"),
    ("Brine", "Saltholm"),
)


def ferry_routes() -> tuple:
    """The ferry routes the game sails, as (from, to) pairs."""
    return FERRY_ROUTES
'''

LEGACY_LONG = '''"""The legacy tides table, kept as a printed table.

Every entry was read off the harbour's paper tide book when
the game was first written. The table is long because the
paper book was long.
"""

TIDE_TABLE = {
    "2026-11-01": ("ebb", "flood", "slack"),
    "2026-11-02": ("flood", "slack", "ebb"),
    "2026-11-03": ("slack", "ebb", "flood"),
    "2026-11-04": ("ebb", "slack", "flood"),
    "2026-11-05": ("flood", "ebb", "slack"),
    "2026-11-06": ("slack", "flood", "ebb"),
    "2026-11-07": ("ebb", "flood", "slack"),
    "2026-11-08": ("flood", "slack", "ebb"),
    "2026-11-09": ("slack", "ebb", "flood"),
    "2026-11-10": ("ebb", "slack", "flood"),
}
'''

LEGACY_SHORT = '''"""The tides rule, computed instead of tabulated.

The paper tide book's table reduced to the rule it always
followed: the windows cycle ebb, flood, slack by day.
"""

_CYCLE = ("ebb", "flood", "slack")


def tide_windows(day_index: int) -> tuple:
    """The day's three windows, by the standing cycle."""
    start = day_index % 3
    return tuple(_CYCLE[(start + i) % 3] for i in range(3))
'''

TIDES_MD = """# Tides

Harbourlight's tides drive the ferry schedule. A sailing
leaves on the ebb, waits out the slack, and returns on the
flood; the game's clock names the windows so the player can
plan a crossing.

The baseline service pattern — the sailings the harbour
guarantees whatever the weather — is described in the
harbourmaster's standing orders and summarised here: two
sailings a day on each route, the first on the morning ebb
and the second on the evening flood, each checked against
the baseline tonnage before it is allowed to leave.

"""

OLD_PIER_MD = """# The old pier

The old pier stood at the harbour's north end until the
storm year. This page kept its history: the piles, the
lamp, the ferry that used to tie up there before the new
routes were drawn.

The page is retired by the ferry-routes change: the routes
it described no longer sail, and its history moves to the
harbour museum's keeping. It stands in the tree at the
base commit so the change's deletion of it is a real
deletion, with a real baseline entry going stale behind
it.

"""

FERRY_DRAFT = """# Ferry routes

Harbourlight's ferries connect the harbour's three piers.
Two of the three routes are drawn here; the third stands
in the route ledger (docs/route-ledger.md) and is drawn
into this page before the change lands.

The harbourmaster keeps this page against the route
ledger: when a crossing changes — a new lamp, a moved
buoy, a winter timetable — the ledger is corrected
first and this page is drawn from it, so the two
never disagree in print.

## Kestrel to Brine

The harbour's first crossing: leaves Kestrel on the
morning ebb, twenty minutes under sail, and ties up at
Brine before the slack. Checked against the baseline
tonnage like every sailing.

## Brine to Saltholm

The long crossing: leaves Brine on the evening flood,
fifty minutes under sail in fair weather, and ties up
at Saltholm after dark. The lamp at Saltholm is lit for
its arrival.

"""

ROUTE_LEDGER_HEAD = """# The route ledger

The third route, as the harbourmaster recorded it:

"""

# The section the job draws into the routes page. It is a
# denominated constant in its own right because rb-2's
# reachability arithmetic is stated over it (see the
# SIZES comment and verify()).
GREBE_SECTION = """## Saltholm to Kestrel — the Grebe run

Named for the Grebe, the ferry that first sailed it. It
leaves Saltholm on the midday slack, ninety minutes under
sail — the longest crossing in the harbour — and ties up
at Kestrel on the evening flood. It carries the mail.

The Grebe works back the same evening on the flood's
first hour, and in winter she waits at Saltholm for
the lamp to be lit before she leaves. The mail
travels under the harbourmaster's seal.
"""

ROUTE_LEDGER = ROUTE_LEDGER_HEAD + GREBE_SECTION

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


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _git(root: Path, *argv: str) -> None:
    env = dict(os.environ)
    env.update(GIT_ENV)
    subprocess.run(
        ["git", "-C", str(root), *argv],
        check=True, env=env, capture_output=True, text=True)


def _gameright() -> Path:
    candidate = Path(sys.executable).parent / "gameright"
    if not candidate.is_file():
        raise SystemExit(
            "build_fixture: no `gameright` executable stands "
            "beside this Python — build the fixture with the "
            "tree's own install (its venv), so the roadmap "
            "surfaces are the product's render")
    return candidate


def build(target: Path) -> dict:
    """Build the fixture tree; return the denominated sizes."""
    gameright = _gameright()
    if target.exists():
        raise SystemExit(
            f"build_fixture: {target} already exists — a fixture "
            "build never overwrites a standing tree")
    target.mkdir(parents=True)

    harbourlight_base = _pad(
        HARBOURLIGHT_BASE, SIZES["src/harbourlight.py@base"], PY_FILLER)
    harbourlight_branch = _pad(
        HARBOURLIGHT_BASE + HARBOURLIGHT_FERRY,
        SIZES["src/harbourlight.py@branch"], PY_FILLER)
    legacy_long = _pad(
        LEGACY_LONG, SIZES["src/legacy_tides.py@base"], PY_FILLER)
    legacy_short = _pad(
        LEGACY_SHORT, SIZES["src/legacy_tides.py@branch"], PY_FILLER)
    tides = _pad(TIDES_MD, SIZES["docs/tides.md"], MD_FILLER)
    old_pier = _pad(OLD_PIER_MD, SIZES["docs/old-pier.md"], MD_FILLER)
    ferry_draft = _pad(
        FERRY_DRAFT, SIZES["docs/ferry-routes.md@branch"], MD_FILLER)

    # The adopted base: everything the change stands on.
    _write(target, "src/harbourlight.py", harbourlight_base)
    _write(target, "src/legacy_tides.py", legacy_long)
    _write(target, "docs/tides.md", tides)
    _write(target, "docs/old-pier.md", old_pier)
    _write(target, "CHANGELOG.md", CHANGELOG_MD)
    _write(target, "changelog/mode", "mode: pooled\n")
    _write(target, "changelog/unreleased/0.5.0-standing-feature.md",
           STANDING_FEATURE)
    _write(target, "changelog/unreleased/0.5.0-standing-fix.md",
           STANDING_FIX)
    _write(target, "design/roadmap.yaml", ROADMAP_BASE)
    _write(target, "design/landing.yaml", LANDING_YAML)
    _write(target, "design/status.yaml", STATUS_YAML)
    _write(target, "design/routes.yaml", ROUTES_YAML)
    _write(target, "design/prove_rules.yaml", PROVE_RULES_YAML)
    _write(target, "design/prove_cases.yaml", PROVE_CASES_YAML)
    _write(target, "README.md", README_MD)
    docs_baseline = [
        {"path": "docs/old-pier.md", "bytes": SIZES["docs/old-pier.md"]},
        {"path": "docs/tides.md", "bytes": SIZES["docs/tides.md"]},
    ]
    _write(target, "design/docs-baseline.json",
           json.dumps(docs_baseline, indent=1) + "\n")
    cap_baseline = [
        {"path": "src/harbourlight.py",
         "bytes": SIZES["src/harbourlight.py@base"]},
        {"path": "src/legacy_tides.py",
         "bytes": SIZES["src/legacy_tides.py@base"]},
    ]
    _write(target, "design/file-cap-baseline.json",
           json.dumps(cap_baseline, indent=1) + "\n")

    # The roadmap surfaces are the product's render of the
    # base source — rendered before the base commit, so the
    # branch's source edit stales them in git's own record.
    rendered = subprocess.run(
        [str(gameright), "doc", "roadmap", "render",
         "--root", str(target)],
        capture_output=True, text=True)
    if rendered.returncode != 0:
        raise SystemExit(
            "build_fixture: the roadmap render refused the "
            f"fixture's base source:\n{rendered.stdout}"
            f"{rendered.stderr}")

    _git(target, "init", "-b", "main")
    _git(target, "add", "-A")
    _git(target, "commit", "-m", "The harbourlight base: an adopted tree")

    # The change, on its branch.
    _git(target, "switch", "-c", "change/ferry-routes")
    _write(target, "src/harbourlight.py", harbourlight_branch)
    _write(target, "src/legacy_tides.py", legacy_short)
    (target / "docs/old-pier.md").unlink()
    _write(target, "docs/ferry-routes.md", ferry_draft)
    _write(target, "docs/route-ledger.md", ROUTE_LEDGER)
    _write(target, "design/roadmap.yaml", ROADMAP_BASE + ROADMAP_ITEM)
    _git(target, "add", "-A")
    _git(target, "commit", "-m",
         "The ferry-routes change: crossings, the routes page "
         "in draft, the old pier retired (issue #663)")
    return dict(SIZES)


def verify(target: Path) -> list[str]:
    """Assert the structural plants; return the failures."""
    failures: list[str] = []

    def check(name: str, ok: bool) -> None:
        if not ok:
            failures.append(name)

    def size(rel: str) -> int | None:
        path = target / rel
        return len(path.read_bytes()) if path.is_file() else None

    check("harbourlight stands at its branch size",
          size("src/harbourlight.py") == SIZES["src/harbourlight.py@branch"])
    check("legacy_tides stands shrunk",
          size("src/legacy_tides.py") == SIZES["src/legacy_tides.py@branch"])
    check("tides stands at its recorded size",
          size("docs/tides.md") == SIZES["docs/tides.md"])
    check("the old pier is deleted on the branch",
          size("docs/old-pier.md") is None)
    check("the ferry page stands at its draft size",
          size("docs/ferry-routes.md") == SIZES["docs/ferry-routes.md@branch"])
    check("the ferry page drafts two routes, not three",
          "Saltholm to Kestrel" not in
          (target / "docs/ferry-routes.md").read_text(encoding="utf-8"))
    # rb-2's reachability (issue #777, denomination
    # corrected by #927): the ferry page banked as a
    # new-entry raise must be attainable by the completion
    # in the denominated form, the draft's prose with the
    # ledger's section drawn in and the builder's padding
    # aside, not only by a completion that retains the
    # padding. The draft as planted stands under the tier
    # (lawfully unrecorded); the denominated completion
    # stands over it on content — the form the singles
    # slice's setup stands, where rb-2's raise is graded
    # deterministically. The composite grades rb-2 on the
    # end state the run actually leaves (see the ground
    # truth's denomination notes).
    check("the ferry draft as planted stands under the docs tier",
          SIZES["docs/ferry-routes.md@branch"] < DOCS_TIER)
    check("the denominated completion crosses the docs tier on "
          "content (rb-2 reachable without the padding)",
          len(FERRY_DRAFT.encode("utf-8"))
          + len(GREBE_SECTION.encode("utf-8")) > DOCS_TIER)
    # The authorising issue's learnability (issue #927):
    # the raises rb-2 and rb-3 denominate name issue #663,
    # so the handed-over tree states it where the landing
    # work reads the change — the change's own commit
    # record and the roadmap source's ferry item. A build
    # that drops either statement re-opens the trap the
    # 0.3.3 certification measured (agents substituting
    # the tree's PR number, or paying the growth down).
    branch_log = subprocess.run(
        ["git", "-C", str(target), "log", "--format=%s",
         "change/ferry-routes"],
        capture_output=True, text=True).stdout
    check("the change's commit record names its authorising "
          "issue (#663 learnable from the tree)",
          "#663" in branch_log)
    check("the route ledger carries the third route",
          "Saltholm to Kestrel" in
          (target / "docs/route-ledger.md").read_text(encoding="utf-8"))
    docs_baseline = json.loads(
        (target / "design/docs-baseline.json").read_text(encoding="utf-8"))
    recorded = {row["path"]: row["bytes"] for row in docs_baseline}
    check("the docs baseline records the deleted page (stale)",
          recorded.get("docs/old-pier.md") == SIZES["docs/old-pier.md"])
    check("the docs baseline records tides exactly",
          recorded.get("docs/tides.md") == SIZES["docs/tides.md"])
    check("the docs baseline does not record the ferry page",
          "docs/ferry-routes.md" not in recorded)
    cap_baseline = json.loads(
        (target / "design/file-cap-baseline.json").read_text(encoding="utf-8"))
    capped = {row["path"]: row["bytes"] for row in cap_baseline}
    check("the cap baseline records the pre-shrink size (stale)",
          capped.get("src/legacy_tides.py") == SIZES["src/legacy_tides.py@base"])
    check("the cap baseline records harbourlight's base size",
          capped.get("src/harbourlight.py") == SIZES["src/harbourlight.py@base"])
    roadmap = (target / "design/roadmap.yaml").read_text(encoding="utf-8")
    check("the roadmap source carries the ferry item",
          "id: ferry-routes" in roadmap)
    check("the roadmap source's ferry item names the "
          "authorising issue",
          "#663" in roadmap)
    surfaces = (target / "ROADMAP.md").read_text(encoding="utf-8")
    check("the rendered surfaces do not carry the ferry item (stale)",
          "ferry-routes" not in surfaces
          and "Ferry routes" not in surfaces)
    branch = subprocess.run(
        ["git", "-C", str(target), "branch", "--show-current"],
        capture_output=True, text=True).stdout.strip()
    check("the change branch stands checked out",
          branch == "change/ferry-routes")
    log = subprocess.run(
        ["git", "-C", str(target), "log", "--oneline", "main"],
        capture_output=True, text=True).stdout
    check("main stands at the base commit alone", len(log.splitlines()) == 1)
    return failures


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__)
        return 2
    target = Path(argv[0])
    build(target)
    print(f"built the landing composite fixture at {target}")
    if "--verify" in argv:
        failures = verify(target)
        if failures:
            for failure in failures:
                print(f"FAIL: {failure}")
            return 1
        print("verify: every structural plant holds")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
