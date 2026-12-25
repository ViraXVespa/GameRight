"""The repo-orientation bundle (issue #615).

A worker grounding itself in a tree under GameRight
needs the tree's standing facts before it can act:
what version line the tree stands on and what its
changelog pool derives, which landing checks the tree
declares, and which prove rules are in force. Until
now those facts were assembled by hand — the witnessed
shape was a compound shell scrape (``head`` of a
baseline test, ``ls`` of changelog/unreleased/, ``cat``
of design/landing.yaml) whose output truncated in the
tool result. The GUIP programme (#552) measured what a
complete packet does to that behaviour: packet-fed
agents ran **0 reads beyond their packet** on all 18
flow runs. A worker hand-scraping orientation facts is
what an incomplete packet looks like in the wild.

``gameright status orient`` serves the bundle: one
read over one tree, at brief time, deriving every fact
fresh from the tree's own declared sources — never a
hand-maintained copy, which is the frozen-roadmap
failure mode — and naming each fact's source the way
the status packet names its provenance:

- **the version line and the changelog state**, from
  CHANGELOG.md and changelog/: the current line (the
  base the changelog machinery derives from), the
  declared mode (changelog/mode), the pending pool
  standing in changelog/unreleased/, and the version
  the pool derives — the label the next entry must be
  named against, derived the way ``next`` derives it:
  anchored to the discovered base ref's pool when a base
  stands (#783), with the derivation's scope line
  (#564) printed so the pool's blindness is named at
  the point of use, not discovered per PR.
- **the landing declaration's check set**, resolved
  exactly as ``status landing-check`` resolves it
  (--config, the status config's ``landing:`` path,
  design/landing.yaml) and parsed with the gate's own
  parser: the check names and their declared commands,
  in declaration order. The gate runs them; the bundle
  only serves the set.
- **the prove rules in force**, from the tree's own
  design records: the declared ruleset
  (design/prove_rules.yaml — which checks, enabled or
  not, their failure classes, the docs-size limit and
  tiers), the standing baselines (the file-cap cap and
  its banked entries in design/file-cap-baseline.json,
  the docs-size banked entries in
  design/docs-baseline.json), and the declared prove
  cases' count when design/prove_cases.yaml stands.
  A tree declaring no ruleset gets the fact named —
  the built-in default ruleset in gameright-prove
  stands — never a copied enumeration that could drift
  from it. The bundle reads the declarations' shape;
  ``gameright prove prove`` remains their judge.
- **the rulings governing the point of work**, from
  the tree's decision record (design/rulings.jsonl,
  read by ``gameright.core.rulings``): the standing
  rulings scoped to the paths and surfaces the caller
  names (--path / --surface; the whole tree when it
  names none), ranked most specific first, newest
  within a tie, served within a briefing budget whose
  overflow is named, with the rulings due for review
  — by movement in their governed files, or by a
  review date carried — named beside them. Proposed,
  retired and superseded rulings govern nothing and
  are counted, not served as rules.

Degradation follows the family's discipline: a source
the tree does not declare is a named absence in the
bundle (a tree with no landing declaration is a fact,
printed — no check set is served and none is
invented); a declared source that cannot be read is a
defect on the run's face and the verdict is FAIL —
the bundle never papers over a malformed declaration
with a partial read; and a tree carrying none of the
orientation sources at all is refused in plain words
— no vacuous PASS over an empty universe. The bundle
is derived at the instant of the run and written
nowhere: it is served, not stored.

The bundle carries facts about the repo, served from
the repo. Nothing else rides it: what a worker is
authorized to do reaches it through the dispatch
channel that briefed it, never through repo content.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status orient`` is a **read** — it reads the tree's
declared sources and writes nothing.
"""
from __future__ import annotations
from .bundle import (
    build_bundle,  # noqa: F401
    bundle_lines,  # noqa: F401
    orient,  # noqa: F401
)
from .changelog import (
    CHANGELOG_DIR_REL,  # noqa: F401
    CHANGELOG_REL,  # noqa: F401
    MODE_REL,  # noqa: F401
    UNRELEASED_REL,  # noqa: F401
)
from .prove import (
    CASES_REL,  # noqa: F401
    DOCS_BASELINE_REL,  # noqa: F401
    FILE_CAP_BASELINE_REL,  # noqa: F401
    RULESET_REL,  # noqa: F401
)
