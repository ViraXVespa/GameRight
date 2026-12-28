"""``gameright signal capture-review``: the signaling
page's standing review capture — one command that
photographs the page's views as one set.

The gap (issue #1238): the page's review captures were
produced by headless-browser code hand-written by each
seat per occasion and discarded after the run, though
a capture is a determined operation.

The joints the issue left open, decided here:

- **Prior art.** ``gameright media capture-review-media``
  (the showcase framing's build review set) already
  carries the set discipline, adopted whole: one folder
  per set, staged and swapped in only when complete,
  every capture stamped in its PNG metadata, a
  ``manifest.json``, a sha stamp verified against the
  tree that bears it. What it cannot do is this page:
  it photographs a build tree's pages full-page at
  fixed widths with no hand on the page, and this
  page's review set is a set of *states* at one target.
- **The flaky step.** The generic engine waits on
  network idle inside a settle budget; this page's
  feed never idles, and the audit harness's capture
  step timed out on it three times in one run (the
  signaling plan's §6 record). This command stands as
  the route for the page's review sets; its engine
  fetches the page and its feed itself and waits on
  the page's own standing signals, never on idle.
- **The target.** The Author's screen target, 720x1600
  device px: a 360x800 viewport at DPR 2.
  ``--target`` names another device size and ``--dpr``
  another ratio; the size must divide by the ratio
  exactly, so a capture's pixels are the target's.
- **The set.** In order: the scene at its three
  standing depths (``scene-depth3/2/1``), a worker's
  flyout, the panel standing, every census trigger's
  card in census order (``trigger-NN-<slug>``), and
  the panel expanded. The page loads stilled, so a
  run's frames are its states, not its motion.
- **The page.** The published page by default;
  ``--url`` names another; ``--root`` serves a local
  tree's ``site/`` — against the same live feed the
  page itself reads. Sets land in
  ``~/workspace/gameright-chat`` unless ``--out``
  names another.
- **The engine.** Headless Chromium through
  Playwright — an optional extra (``capture``),
  declared in its deps manifest; without it, or without
  Pillow (the stamp), the command refuses in plain
  words."""
from __future__ import annotations
from .review import (
    build_signal_capture_review,  # noqa: F401
    capture_review,  # noqa: F401
)
from .target import (
    DPR,  # noqa: F401
    PUBLISHED_URL,  # noqa: F401
    SETTLE_MS,  # noqa: F401
    ShootError,  # noqa: F401
    TARGET,  # noqa: F401
    _engine_ready,  # noqa: F401
    parse_target,  # noqa: F401
    slugify,  # noqa: F401
)
