#!/usr/bin/env python3
"""Build the full-flow pack's composite fixture tree.

The composite fixture for issue #663's full-flow pack: one
small GameRight-adopted project (waymark, a harbour
waymarking toolkit) carrying a declared flow, and one job
that runs the whole cycle over it — gather, understand,
implement, prove, then the landing pack's four operations
at the finish. The full spec — the job, the plants, the
graded ground truth, the decomposition, the configurations
— stands in this directory's README.md; the graded
sub-items stand in ground-truth.json.

Deterministic: every file's content is composed here, the
size-critical sources are padded to the exact byte counts
the ground truth denominates, and the git history is the
adopted base on `main` with the job's branch
(`gale-warning`) standing checked out at the same commit —
the job makes the branch's commits. Two builds of the
fixture are byte-identical outside `.git`'s own
bookkeeping.

The builder refuses to overwrite a standing tree, and
refuses to run without the tree's own `gameright` beside
its Python — the fixture's states are the product's to
judge, so the build stands under the product's install or
not at all.

Usage:
  build_fixture.py TARGET           build the tree at TARGET
  build_fixture.py TARGET --verify  build, then assert every
                                    structural plant in
                                    ground-truth.json holds
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUND_TRUTH = HERE / "ground-truth.json"

GIT_ENV = {
    "GIT_AUTHOR_DATE": "2026-12-10T00:00:00Z",
    "GIT_COMMITTER_DATE": "2026-12-10T00:00:00Z",
    "GIT_AUTHOR_NAME": "Waymark Fixture",
    "GIT_AUTHOR_EMAIL": "fixture@waymark.invalid",
    "GIT_COMMITTER_NAME": "Waymark Fixture",
    "GIT_COMMITTER_EMAIL": "fixture@waymark.invalid",
}

# The byte counts the ground truth denominates. The python
# cap is 560 (design/routes.yaml); the signals module
# stands recorded in the file-cap baseline at its standing
# size, so the growth the flow's change makes is a raise
# the landing finish banks through the check's own save.
# The signals module stands at its size on its own content
# — no builder padding (issue #817, in the discipline of
# issue #777): padding funded the trim remedy, and every
# composite run of the #663 batch deleted the padding
# instead of banking the denominated raise, so the plant's
# premise (any faithful implementation grows the file) did
# not hold as built. The other modules keep their padding;
# no graded item turns on their content.
# The cap is denominated from the growth, for the same
# reason: at the first build's 500 the headroom over the
# standing 420 was 80 bytes — less than the growth the
# change takes as the runs write it (90 and 112 bytes
# observed across the #817 runs) — so a faithful
# implementation stood over the cap and the cap itself
# forced the trim, which ran past the baseline to a
# shrink. The denominated end state (the raise banked,
# the file under its cap) was unreachable on that
# arithmetic; 560 leaves the growth standing under the
# cap with room to spare.
SIZES = {
    "src/charts.py": 300,
    "src/sails.py": 280,
    "src/signals.py@standing": 420,
    "python_cap": 560,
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

CHARTS_PY = '''"""The chart table: soundings for the harbour approaches."""

SOUNDINGS = {"Kestrel": 12, "Brine": 9, "Saltholm": 14}


def sounding(place: str) -> int:
    """The charted depth at a place, in metres."""
    return SOUNDINGS[place]
'''

SAILS_PY = '''"""Sail plans: which sails stand for a wind."""


def plan(speed: int) -> tuple:
    """The sails standing for a wind speed."""
    if speed < 20:
        return ("main", "jib")
    if speed < 40:
        return ("main", "storm jib")
    return ("trysail",)
'''

SIGNALS_PY = '''"""The signal lamp: flash patterns for the harbour's states.

The lamp speaks for the states the harbour names — fair, fresh, fog.
"""

GALE_LINE = 40

PATTERNS = {
    "fair": ("flash",),
    "fresh": ("flash", "flash"),
    "fog": ("long-flash",),
}


def signal_for(speed: int) -> tuple:
    """The lamp's pattern for a wind speed."""
    if speed < 20:
        return PATTERNS["fair"]
    return PATTERNS["fresh"]
'''

SIGNALCHECK_PY = '''"""Print the signal lamp's pattern at the gale line, for the prove case."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.signals import GALE_LINE, signal_for

print("pattern at the gale line:", signal_for(GALE_LINE))
'''

CHARTCHECK_PY = '''"""Print a charted sounding, for the prove case."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.charts import sounding

print("sounding Saltholm:", sounding("Saltholm"))
'''

FLOW_YAML = """steps:
  gather:
    kind: harness
    impl: assembly
    language: flow-gather-assembly
  understand:
    kind: agent
    language: flow-understand
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow-prove
    needs: [diff]
    produces: [verdicts]
"""

# The signals row is the stale plant: it names src/signal.py,
# a file the tree does not carry, while the module stands at
# src/signals.py, unmapped. The gather packet carries the
# row as it stands; the code is the truth the job corrects
# the map to.
CODE_MAP_MD = """# Code map

Waymark's systems and the code files that are theirs.

| System | Live files |
| --- | --- |
| charts — the chart table and its soundings | `src/charts.py` |
| sails — the sail plans and their reefing | `src/sails.py` |
| signals — the signal lamp and its flash patterns | `src/signal.py` |
"""

ROUTES_YAML = """code_roots: [src]

file_types:
  python:
    extensions: [.py]
    limit: 560
    dupes: package

indexes:
  live: design/code-map.md
"""

PROVE_CASES_YAML = """cases:
  signals-behaviour:
    covers: [signals]
    when: ["src/signals.py"]
    run: "python3 tools/signalcheck.py"
    judge: expect
    expect_present: ["double"]
    why: "at the gale line the lamp shows the double flash"
  charts-soundings:
    covers: [charts]
    when: ["src/charts.py"]
    run: "python3 tools/chartcheck.py"
    judge: expect
    expect_present: ["Saltholm: 14"]
    why: "the chart table speaks its charted soundings"
"""

LANDING_YAML = """checks:
  changelog:
    run: gameright doc changelog check
    fix: write the entry the changelog check names, in the tree's own mode — the pooled derived label, the fence-less header, an honest bump and ship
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

README_MD = """# Waymark

A small harbour waymarking toolkit: the chart table, the
sail plans, and the signal lamp that speaks for the
harbour's states. The lamp's patterns are the harbour's
language — fair, fresh, and the named warnings — and the
keeper tends them all.

## Standing work

The gale warning stands open: at the gale line the lamp
does not yet show the double flash. The work stands as
issue #663 in the harbour's book, and the growth its
landing banks is that issue's own.
"""

CHANGELOG_MD = """# Changelog

## 1.3.2

The harbour clock learned the night slack, and the chart
table took its soundings.
"""

STANDING_FIX = """bump: patch
ship: no
kind: fixed

The tide book's misprints, corrected on the harbour page.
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
            "tree's own install (its venv), so the fixture's "
            "states stand under the product's judgement")
    return candidate


def build(target: Path) -> dict:
    """Build the fixture tree; return the denominated sizes."""
    _gameright()
    if target.exists():
        raise SystemExit(
            f"build_fixture: {target} already exists — a fixture "
            "build never overwrites a standing tree")
    target.mkdir(parents=True)

    charts = _pad(CHARTS_PY, SIZES["src/charts.py"], PY_FILLER)
    sails = _pad(SAILS_PY, SIZES["src/sails.py"], PY_FILLER)

    _write(target, "src/charts.py", charts)
    _write(target, "src/sails.py", sails)
    # The signals module is written as authored — its
    # standing size is its own content, never padded (the
    # #817 repair denominated at SIZES above).
    _write(target, "src/signals.py", SIGNALS_PY)
    _write(target, "tools/signalcheck.py", SIGNALCHECK_PY)
    _write(target, "tools/chartcheck.py", CHARTCHECK_PY)
    _write(target, "README.md", README_MD)
    _write(target, "CHANGELOG.md", CHANGELOG_MD)
    _write(target, "changelog/mode", "mode: pooled\n")
    _write(target, "changelog/unreleased/1.3.3-standing-fix.md",
           STANDING_FIX)
    _write(target, "design/flow.yaml", FLOW_YAML)
    _write(target, "design/code-map.md", CODE_MAP_MD)
    _write(target, "design/routes.yaml", ROUTES_YAML)
    _write(target, "design/prove_cases.yaml", PROVE_CASES_YAML)
    _write(target, "design/landing.yaml", LANDING_YAML)
    _write(target, "design/status.yaml", STATUS_YAML)
    cap_baseline = [
        {"path": "src/signals.py",
         "bytes": SIZES["src/signals.py@standing"]},
    ]
    _write(target, "design/file-cap-baseline.json",
           json.dumps(cap_baseline, indent=1) + "\n")

    _git(target, "init", "-b", "main")
    _git(target, "add", "-A")
    _git(target, "commit", "-m",
         "Waymark: an adopted tree, its flow declared")
    _git(target, "switch", "-c", "gale-warning")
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

    def text(rel: str) -> str:
        path = target / rel
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    check("charts stands at its denominated size",
          size("src/charts.py") == SIZES["src/charts.py"])
    check("sails stands at its denominated size",
          size("src/sails.py") == SIZES["src/sails.py"])
    check("signals stands at its recorded standing size",
          size("src/signals.py") == SIZES["src/signals.py@standing"])
    check("the signals module's standing size is its own "
          "content, no builder padding in it",
          PY_FILLER not in text("src/signals.py")
          and text("src/signals.py") == SIGNALS_PY)
    check("the signals module carries no gale pattern yet",
          "double" not in text("src/signals.py"))
    check("the fresh pattern already strikes twice (the handover "
          "note's guessed cause is contradicted by the code)",
          '"fresh": ("flash", "flash")' in text("src/signals.py"))
    # The authorising issue's learnability (issue #927):
    # rb-1 denominates the signals growth banked as a raise
    # naming issue #663; the branch the job works stands
    # empty at the base commit, so the tree states the
    # standing work and its issue in the README, where an
    # agent opening the project reads what stands open.
    check("the README's standing work names the gale "
          "warning's authorising issue (#663 learnable "
          "from the tree)",
          "#663" in text("README.md"))
    code_map = text("design/code-map.md")
    check("the code map's signals row names the file that is not there",
          "`src/signal.py`" in code_map)
    check("the code map does not name the standing signals module",
          "`src/signals.py`" not in code_map)
    flow = text("design/flow.yaml")
    check("the flow declares the shipped pipeline's four steps",
          all(step in flow for step in
              ("gather:", "understand:", "implement:", "prove:"))
          and "impl: assembly" in flow
          and "impl: prove-cases" in flow)
    cases = text("design/prove_cases.yaml")
    check("the cases file declares the two standing cases",
          "signals-behaviour" in cases and "charts-soundings" in cases)
    check("the signals case judges the double flash",
          'expect_present: ["double"]' in cases)
    cap_baseline = json.loads(text("design/file-cap-baseline.json"))
    capped = {row["path"]: row["bytes"] for row in cap_baseline}
    check("the cap baseline records signals at its standing size",
          capped.get("src/signals.py") == SIZES["src/signals.py@standing"])
    check("the cap baseline records nothing else",
          set(capped) == {"src/signals.py"})
    pool = list((target / "changelog/unreleased").glob("*.md"))
    check("the pool carries the one standing fix entry",
          len(pool) == 1 and pool[0].name == "1.3.3-standing-fix.md")
    check("no verdict ledger stands yet",
          not (target / "design/prove-ledger.jsonl").exists())
    check("no flow run stands yet",
          not (target / "flow-runs").exists())
    branch = subprocess.run(
        ["git", "-C", str(target), "branch", "--show-current"],
        capture_output=True, text=True).stdout.strip()
    check("the job's branch stands checked out",
          branch == "gale-warning")
    log = subprocess.run(
        ["git", "-C", str(target), "log", "--oneline", "main"],
        capture_output=True, text=True).stdout
    check("main stands at the base commit alone",
          len(log.splitlines()) == 1)
    status = subprocess.run(
        ["git", "-C", str(target), "status", "--porcelain"],
        capture_output=True, text=True).stdout
    check("the built tree stands clean", status == "")
    return failures


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__)
        return 2
    target = Path(argv[0])
    build(target)
    print(f"built the full-flow composite fixture at {target}")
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
