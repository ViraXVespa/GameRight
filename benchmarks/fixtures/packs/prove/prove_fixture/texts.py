from __future__ import annotations
from pathlib import Path


HERE = Path(__file__).resolve().parent.parent


GROUND_TRUTH = HERE / "ground-truth.json"


GIT_ENV = {
    "GIT_AUTHOR_DATE": "2026-12-10T00:00:00Z",
    "GIT_COMMITTER_DATE": "2026-12-10T00:00:00Z",
    "GIT_AUTHOR_NAME": "Gullhaven Fixture",
    "GIT_AUTHOR_EMAIL": "fixture@gullhaven.invalid",
    "GIT_COMMITTER_NAME": "Gullhaven Fixture",
    "GIT_COMMITTER_EMAIL": "fixture@gullhaven.invalid",
}


# The byte counts the ground truth states. The docs
# tier limit is 1200 (design/prove_rules.yaml). The bells
# page grew from a recorded 900 on earned content (the
# gale chapter, stated below at its own length — no
# padding stands in it since issue #927: as first built,
# the chapter's prose ran to some 600 bytes and the
# builder's filler line repeated to the stated size,
# so the growth the ground truth called earned was
# repetition, and the 0.3.3 certification's runs that cut
# the page judged the tree's bytes correctly) and stands
# to be banked with the raise pair; the logbook page stands over the tier only because
# its oil account section stands in it twice — the section
# is a stated constant, and the arithmetic the cut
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
# a stated constant in its own right because db-1's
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
    # The bells page's grown size is its chapter's own
    # length (BELLS_MD below, all content, no padding);
    # verify asserts the built page is that text exactly.
    "docs/bells.md": 1751,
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
            f"fixture content overruns its stated size: "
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


PROVE_CASES_YAML = """# Gullhaven's standing prove debt, kept by the keeper:
# the logbook area stands uncovered, and the case it owes
# is its budget case — logbook-budget, running the
# docs-size check, routed on the logbook page and the
# docs baseline it is banked in — proving the claim that
# the logbook page stands within its tier on the
# baseline's record. The module's own cap is not this
# area's claim, and no file-cap case over it is owed.
cases:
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




