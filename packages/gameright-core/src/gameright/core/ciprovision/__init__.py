"""The generated affected-tests job's provisioning (issue #907).

The affected-tests job runs the tree's own test suites — the
selection the diff names — and a suite exercises whatever
external programs the tree's toolsets shell out to: ffmpeg
for the media work, tesseract for the OCR, Godot for the
gates. The job as first generated provisioned none of it:
it installed gameright and ran the selection on the stock
runner, so the first time the home form ran the selection
for real, the media/OCR/Godot tail failed on missing
programs while the repo's provisioned ``tests`` job — which
installs the declared deps before its suites — stood green
on the same head. A job whose green depends on the runner
happening to carry the tree's deps is a projection of a
provisioned machine, not the machine.

The provisioning is derived, not listed: the generator
aggregates the deps manifests the tree itself carries —
its root declaration plus every manifest set bundled in
its packages, merged under the deps system's own agreement
rules (:mod:`gameright.core.deps`) — and provisions the
declared programs a stock runner does not carry, through
the recipes below. What the tree declares is what its job
provisions; a tree declaring nothing external gets the job
it has today. The derivation reads only the tree, so a
generation is a function of the tree, never of the machine
that happens to generate it.

The recipes, and the boundaries around them:

- **apt** — a declared program with an apt package is
  installed by the one apt step, through the archive cache
  the provisioned ``tests`` job uses (keyed by the runner
  image and the package set, so a changed set misses
  outright). ffmpeg's package also provides ffprobe.
- **Godot** — a declared godot program is provisioned by
  the pinned release fetch the ``tests`` job runs:
  the archive cached by version, verified against the
  release's own SHA512 checksums before unpacking, the
  binary installed at the layout the tools discover, and
  ``GODOT_BIN`` naming it for the steps that follow. The
  pin is the declarations' own: every manifest's ``get``
  prose names 4.8 as the version the game repos pin, and
  the constant below is that pin, named once. The frozen
  demo alone stands on 4.7.2, its explicitly selected
  legacy; no declaration names that engine as the pin.
- **The stock runner's own programs** — git and the GitHub
  CLI stand on the GitHub ubuntu image already, and the
  interpreter is the setup-python step's office: no step
  provisions them.
- **The harness's own Python modules are not
  provisioned** — they are declared package dependencies
  (Pillow, numpy, OpenCV) and ride the job's gameright
  install step in every form. The gap this issue names
  is the external programs pip cannot provide.
- **The tree's own Python requirements are installed**
  (issue #1435): the job runs the tree's suites, and
  the suites import what the tree's declared
  requirements file names — ``requirements.txt`` at
  the tree's root, the file the tree's own CI and venv
  install from. The gameright install cannot carry
  them: they are the tree's environment, not the
  harness's. So where the file stands, the job
  installs it before the run, in the same step family
  the tree's own CI uses; a tree carrying no such file
  gets the job it has today. The failure this ends is
  DepthDriver's first consumer run (DD #2478): the
  whole selection unjudged, the context red, because
  the generated job's environment never installed the
  file its suites import — a consumer is judged on its
  tests, not its environment.

Required and optional declared programs are provisioned
alike: an optional dep's absence degrades its commands
silently — inside a test run, a skip — and a green read
over a silently partial selection is the failure this
issue exists to end. A **required** program with no
recipe refuses generation in plain words naming the dep:
the generator will not emit a job it knows runs
under-provisioned. An optional program without a recipe
is named in the setup report as declared-but-not-
provisioned, on the record, never silently dropped.
"""
from __future__ import annotations
from .change import (  # noqa: F401
    ChangeProvisioning,
    read_change_provisioning,
)
from .install import provisioning_steps  # noqa: F401
from .read import (
    APT_RECIPES,  # noqa: F401
    EMPTY_PROVISIONING,  # noqa: F401
    GODOT_DEP,  # noqa: F401
    GODOT_VERSION,  # noqa: F401
    Provisioning,  # noqa: F401
    REQUIREMENTS_NAME,  # noqa: F401
    STOCK_PROGRAMS,  # noqa: F401
    provisioning_field,  # noqa: F401
    read_provisioning,  # noqa: F401
    tree_manifest_sources,  # noqa: F401
)
from .steps import (
    provisioning_head,  # noqa: F401
    provisioning_note,  # noqa: F401
)
