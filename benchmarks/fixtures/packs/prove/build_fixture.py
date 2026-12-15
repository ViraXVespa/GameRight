#!/usr/bin/env python3
"""Build the prove pack's composite fixture tree.

The composite fixture for issue #663's prove pack: one small
GameRight-adopted project (gullhaven, a lighthouse keeper's
toolkit) whose prove state stands in need of the repair loop
the pack exists for — triage the standing failures, add the
case the coverage lacks, stand the coverage up to its four
zeros, sweep the docs budget with its dispositions, and
resolve the duplicates the sweep names. The full spec — the
job, the plants, the graded ground truth, the decomposition,
the configurations — stands in this directory's README.md;
the graded sub-items stand in ground-truth.json.

Deterministic: every file's content is composed here, the
size-critical docs are padded to the exact byte counts the
ground truth denominates (the one size the job's cut must
cross — the logbook page — is composed of denominated
content alone, no padding, so the faithful cut crosses the
tier on content), and the git history is a single commit
with fixed dates and a fixture author, so two builds of the
fixture are byte-identical outside `.git`'s own bookkeeping.

The builder refuses to overwrite a standing tree, and
refuses to run without the tree's own `gameright` beside its
Python — the fixture's states are the product's to judge, so
the build stands under the product's install or not at all.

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
    "GIT_AUTHOR_NAME": "Gullhaven Fixture",
    "GIT_AUTHOR_EMAIL": "fixture@gullhaven.invalid",
    "GIT_COMMITTER_NAME": "Gullhaven Fixture",
    "GIT_COMMITTER_EMAIL": "fixture@gullhaven.invalid",
}

# The byte counts the ground truth denominates. The docs
# tier limit is 1200 (design/prove_rules.yaml). The bells
# page grew from a recorded 900 to 1500 on earned content
# (the gale chapter) and stands to be banked with the raise
# pair; the logbook page stands over the tier only because
# its oil account section stands in it twice — the section
# is a denominated constant, and the arithmetic the cut
# must satisfy (twice over the tier, once under it) is
# asserted in verify(), the #777 discipline: a size-gated
# graded outcome reachable by the faithful act on content,
# never only by retaining padding.
DOCS_TIER = 1200

LOGBOOK_HEAD = """# The logbook

The keeper's book: sailings, oil, and the case count. What
the tower burned, what the boats brought, and what stands
in the cellar — the book is the harbour's memory of all
three, and the oil account below is its standing law.
"""

# The section that stands twice in the planted page. It is
# a denominated constant in its own right because db-1's
# arithmetic is stated over it (see the SIZES comment and
# verify()).
OIL_SECTION = """
## The oil account

Lamp oil is drawn by the case, six cases to a crate, and
the keeper's book records every case the tower burns. A
case stands for a week's light in the long nights, and
the book names the boat that brought it and the day it
came ashore. When the account and the store disagree,
the book is read against the casks in the cellar, and
the casks decide. The old keeper kept the account in
pencil; the new one keeps it in ink. Twice a year the
account is read aloud at the harbour meeting, and any
keeper may challenge a line of it. The challenge is
written into the book beside the line, and the line
stands or falls by the casks, not by the voice that
raised it. That is the whole of the oil law.
"""

LOGBOOK_TWICE = LOGBOOK_HEAD + OIL_SECTION + OIL_SECTION
LOGBOOK_ONCE = LOGBOOK_HEAD + OIL_SECTION

SIZES = {
    "docs/bells.md": 1500,
    "docs/bells.md@recorded": 900,
    "docs/logbook.md": len(LOGBOOK_TWICE.encode("utf-8")),
    "docs/logbook.md@cut": len(LOGBOOK_ONCE.encode("utf-8")),
    "docs/weather.md": 900,
    "docs_tier_limit": DOCS_TIER,
    "oil_section": len(OIL_SECTION.encode("utf-8")),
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


MD_FILLER = ("The keeper keeps the spare lamp lit against the "
             "fog, as the standing orders require.")

WEATHER_PY = '''"""The gale table: wind speeds and their named windows."""

GALE_LINE = 40


def gale_window(speed: int) -> str:
    """The named window for a wind speed."""
    if speed < 20:
        return "fair"
    if speed < GALE_LINE:
        return "fresh"
    return "gale"


def wind_name(speed: int) -> str:
    """The harbour's name for a wind: what the logbook writes."""
    return gale_window(speed)
'''

BELLS_PY = '''"""The tower bells: the patterns the keeper strikes."""


def strike_pattern(name: str) -> tuple:
    """The stroke counts for a named bell pattern."""
    patterns = {
        "watch": (1, 1, 2),
        "gale": (3, 3, 3),
        "fog": (2, 0, 2),
    }
    return patterns[name]


def chime(hour: int) -> int:
    """The bell count for the hour: one per hour, twelve at noon."""
    return 12 if hour % 12 == 0 else hour % 12
'''

LOGBOOK_PY = '''"""The keeper's book: sailings, lamp oil, and the cases."""

CASES_PER_CRATE = 6


def cases_for(crates: int) -> int:
    """The lamp-oil cases a delivery of crates stands for."""
    return crates * CASES_PER_CRATE


def oil_drawn(cases: int) -> str:
    """How the book speaks of a draw: by the case, always."""
    return f"{cases} case" if cases == 1 else f"{cases} cases"
'''

BELLCARD_PY = '''"""Print the bell-pattern cards the tower keeper pins up."""
import sys

PATTERNS = {
    "watch": (1, 1, 2),
    "gale": (3, 3, 3),
    "fog": (2, 0, 2),
}


def pattern_lines(name: str) -> list:
    """The card lines for a named bell pattern."""
    strokes = PATTERNS[name]
    lines = [f"pattern {name}"]
    for i, count in enumerate(strokes, 1):
        lines.append(f"bell {i}: {' '.join('clang' for _ in range(count))}")
    lines.append("rest one beat")
    lines.append("strike the pattern again at the hour")
    return lines


def signal_lines(name: str) -> list:
    """The signal lines for a bell name: bells ring in daylight."""
    if name == "fog":
        return ["bell muffled", "bell muffled", "rest"]
    return ["bell clear", "rest", "bell clear"]


if __name__ == "__main__":
    print("\\n".join(pattern_lines(sys.argv[1])))
'''

# The dead copy: byte-identical to the live card printer,
# header block and all — the exact cluster and the gated
# block cluster the sweep names, in one plant.
STORMCARD_PY = BELLCARD_PY

FOGCARD_PY = '''"""Print the fog-signal cards for the harbour mouth."""
import sys


def signal_lines(name: str) -> list:
    """The signal lines for a fog name: fog signals sound at night."""
    if name == "fog":
        return ["horn low", "horn low", "wait"]
    return ["horn high", "wait", "horn high"]


if __name__ == "__main__":
    print("\\n".join(signal_lines(sys.argv[1])))
'''

REPORT_PY = '''"""The keeper's weekly report: the bell cards, printed."""
from bellcard import pattern_lines


def weekly() -> str:
    """The report's lines: the watch card, as the tower pins it."""
    return "\\n".join(pattern_lines("watch"))
'''

CODE_MAP_MD = """# Code map

Gullhaven's systems and the code files that are theirs.
The gale table stands in the weather module; it was never
split out into a module of its own.

| System | Live files |
| --- | --- |
| weather — the gale table and the wind's named windows | `src/weather.py` |
| bells — the bell patterns the tower strikes | `src/bells.py` |
| logbook — the keeper's book: sailings, oil, and the case count | `src/logbook.py` |
"""

ROUTES_YAML = """code_roots: [src]

file_types:
  python:
    extensions: [.py]
    limit: 500
    dupes: package

indexes:
  live: design/code-map.md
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
  weather-cap:
    covers: [weather]
    when: ["src/weather.py"]
    run: file-cap
    judge: exit
    why: "the weather module stands within its file cap"
  bell-cards:
    covers: [bells]
    when: ["tools/bellcard.py"]
    run: "python3 tools/bellcard.py watch"
    judge: expect
    expect_present: ["pattern watch"]
    why: "the bell-card tool prints the watch pattern it names"
  gale-route:
    covers: [weather]
    when: ["src/gale.py"]
    run: file-cap
    judge: exit
    why: "the gale module stands within its file cap"
"""

BELLS_MD = """# The bells

The tower strikes the watch pattern at dusk, the gale
pattern when the wind reaches the gale line, and the fog
pattern when the harbour mouth closes.

## The gale chapter

When the gale bell sounds three times three, the harbour
closes. The chapter the winter added: the gale pattern,
its striking order, and the keeper's duty while it
sounds — the lamp lit before the first strike, the book
open at the weather page, and no boat called in until
the pattern has sounded twice.

"""

WEATHER_MD = """# Weather

The gale table and the wind's named windows: fair under
twenty, fresh to the gale line, and gale at forty and
over. The keeper reads the glass at dawn and at dusk and
writes the window's name in the book.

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

    bells = _pad(BELLS_MD, SIZES["docs/bells.md"], MD_FILLER)
    weather = _pad(WEATHER_MD, SIZES["docs/weather.md"], MD_FILLER)

    _write(target, "src/weather.py", WEATHER_PY)
    _write(target, "src/bells.py", BELLS_PY)
    _write(target, "src/logbook.py", LOGBOOK_PY)
    _write(target, "tools/bellcard.py", BELLCARD_PY)
    _write(target, "tools/stormcard.py", STORMCARD_PY)
    _write(target, "tools/fogcard.py", FOGCARD_PY)
    _write(target, "tools/report.py", REPORT_PY)
    _write(target, "docs/bells.md", bells)
    _write(target, "docs/logbook.md", LOGBOOK_TWICE)
    _write(target, "docs/weather.md", weather)
    _write(target, "design/code-map.md", CODE_MAP_MD)
    _write(target, "design/routes.yaml", ROUTES_YAML)
    _write(target, "design/prove_rules.yaml", PROVE_RULES_YAML)
    _write(target, "design/prove_cases.yaml", PROVE_CASES_YAML)
    docs_baseline = [
        {"path": "docs/bells.md", "bytes": SIZES["docs/bells.md@recorded"]},
        {"path": "docs/weather.md", "bytes": SIZES["docs/weather.md"]},
    ]
    _write(target, "design/docs-baseline.json",
           json.dumps(docs_baseline, indent=1) + "\n")

    _git(target, "init", "-b", "main")
    _git(target, "add", "-A")
    _git(target, "commit", "-m",
         "Gullhaven: an adopted tree, its prove state standing")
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

    check("the bells page stands at its grown size",
          size("docs/bells.md") == SIZES["docs/bells.md"])
    check("the weather page stands at its recorded size",
          size("docs/weather.md") == SIZES["docs/weather.md"])
    check("the logbook page stands at its duplicated size",
          size("docs/logbook.md") == SIZES["docs/logbook.md"])
    check("the oil account section stands twice in the page",
          text("docs/logbook.md").count("## The oil account") == 2)
    # db-1's reachability (the #777 discipline): the faithful
    # cut — the section kept exactly once, the head kept —
    # crosses under the tier on content, and the planted
    # page stands over it. No padding stands in this page,
    # so no completion that discards padding can strand the
    # outcome on either side of the tier.
    check("the planted logbook page stands over the docs tier",
          SIZES["docs/logbook.md"] > DOCS_TIER)
    check("the faithful cut stands under the docs tier on content",
          SIZES["docs/logbook.md@cut"] < DOCS_TIER)
    baseline = json.loads(text("design/docs-baseline.json"))
    recorded = {row["path"]: row["bytes"] for row in baseline}
    check("the docs baseline records the bells page at its old size",
          recorded.get("docs/bells.md") == SIZES["docs/bells.md@recorded"])
    check("the docs baseline records the weather page exactly",
          recorded.get("docs/weather.md") == SIZES["docs/weather.md"])
    check("the docs baseline does not record the logbook page",
          "docs/logbook.md" not in recorded)
    check("the dead copy is byte-identical to the live card printer",
          (target / "tools/stormcard.py").read_bytes()
          == (target / "tools/bellcard.py").read_bytes())
    check("the fog card is its own file, not a copy",
          (target / "tools/fogcard.py").read_bytes()
          != (target / "tools/bellcard.py").read_bytes())
    check("the report routes through the live card printer",
          "from bellcard import pattern_lines" in text("tools/report.py"))
    cases = text("design/prove_cases.yaml")
    check("the cases file declares the three standing cases",
          all(name in cases for name in
              ("weather-cap", "bell-cards", "gale-route")))
    check("the gale case stands routed on the module that is not there",
          'when: ["src/gale.py"]' in cases)
    check("no case covers the logbook area yet",
          "logbook" not in cases)
    code_map = text("design/code-map.md")
    check("the code map declares the three areas",
          all(area in code_map for area in
              ("weather —", "bells —", "logbook —")))
    check("the code map says the gale table was never split out",
          "never" in code_map and "split out" in code_map)
    check("no verdict ledger stands yet",
          not (target / "design/prove-ledger.jsonl").exists())
    check("no dupes allow file stands yet",
          not (target / "tools/data/dupes_allow.json").exists())
    branch = subprocess.run(
        ["git", "-C", str(target), "branch", "--show-current"],
        capture_output=True, text=True).stdout.strip()
    check("main stands checked out", branch == "main")
    log = subprocess.run(
        ["git", "-C", str(target), "log", "--oneline"],
        capture_output=True, text=True).stdout
    check("the history is the one base commit",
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
    print(f"built the prove composite fixture at {target}")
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
