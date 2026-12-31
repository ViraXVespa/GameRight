"""The coupled-tree form a tree declares for its generated CI.

Detection for :mod:`gameright.core.cisetup`'s generation
(issue #806): the shapes a coupled consumer's standing
workflow carries that the published-install generation did
not emit — the coupling path steps, and the guard-gated job
shape — read from the declarations the tree itself commits,
so generation can carry the tree's form instead of silently
reverting it at a regeneration.

Two declarations, both the tree's own:

- **The coupling declaration** (``coupling.toml`` at the
  tree's root, the house coupling pattern): a partner the
  tree *consumes* — a partner entry carrying ``packages`` —
  whose name or URL names gameright makes the tree a coupled
  consumer of the harness. The generated jobs then check the
  partner out beside the tree and install its toolsets from
  that checkout into the job's own environment (GR #2962 —
  the judging legs run on the install, so their verdicts
  keep installed-distribution provenance; consumption by
  path remains the workstation's form, GR #2924), so CI
  judges with the partner's live main — the same tree a
  coupled workstation judges with — and no job keeps a
  published-copy route. The tree's own coupling tool
  (``tools/coupling.py``, which the pattern has every
  coupled tree carry) is the coupling's carrier in the
  tree, the standing file the detection reads for it.
  The entry's ``packages`` name the toolsets the tree
  consumes, and generation stands each job surface on
  that list (issue #826): a surface whose check a toolset
  the declaration does not consume registers is not
  wired. The path set itself no longer stands on that
  list: the coupling tool derives what it serves from
  the partner tree's own declaration (issue #1004), so a
  distribution joining the partner enters every coupled
  consumption with no consumer's list changing by hand — the
  declared list remains the tree's statement of what it
  consumes, which is what the surface wiring reads.
  The declaration's optional ``[ci]`` table carries the one
  CI fact no other declaration names: ``python``, the
  interpreter version the tree's jobs run (the version its
  suite tests). Absent, the generator's standing default
  stands.
- **The guard registry**: a tree carrying the guard tool
  declares, in its registry, which surfaces a change can
  stale. A plain job whose surface the registry names is
  gated on the change touching that surface's inputs, and
  a not-touched job reports a skip verdict, so its green
  reads as a skip rather than a pass. The registry's home
  is the tree's affected declaration where the tree
  carries one (issue #2112): the ``guards:`` mapping of
  ``design/affected.yaml``, read in the form the prove
  judge takes it — a tree can retire the tool's literal
  and the registry has the declaration as its single
  home. A tree that has not adopted the declaration
  declares its registry in the guard tool's own text
  (``tools/affected_tests.py``), read from the file's
  text — the generator emits text and never imports the
  tree's code — under the surface key's own spelling
  rule (``code-map`` is guarded as ``code_map``).

The home form is no declaration at all: a tree carrying
the harness source (``packages/gameright-*/pyproject.toml``)
is the harness's own tree — the partner every coupling
names — and its generated jobs install gameright from the
checkout itself (issue #902), so the tree is judged by its
own build. The read stands ahead of the coupling read:
such a tree is never a consumer of itself.

A declaration that stands but cannot be read — an
unparseable coupling file, a consuming partner missing
its URL, branch or directory, a coupling tool the tree
does not carry, a guard tool with no readable registry —
is a problem in plain words, and generation refuses on
it: a broken declaration is reported, never silently
defaulted past, the rule every ``setup ci`` detection
keeps.
"""
from __future__ import annotations
from .detect import detect_ci_form  # noqa: F401
from .forms import (
    COUPLING_REL,  # noqa: F401
    COUPLING_TOOL_REL,  # noqa: F401
    CiForm,  # noqa: F401
    CoupledForm,  # noqa: F401
    DEFAULT_PYTHON,  # noqa: F401
    GUARD_TOOL_REL,  # noqa: F401
    HomeForm,  # noqa: F401
    guard_name,  # noqa: F401
)
