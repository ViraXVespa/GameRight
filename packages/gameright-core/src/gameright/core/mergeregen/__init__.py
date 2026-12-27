"""Generated files, merged by regeneration: the merge driver
and the resolver that finishes what it stops (issue #840).

The house discipline on conflicted landings was manual for every
desk: take the landed side of a generated file whole, regenerate
it on the merged tree, never hand-merge the markers out.
DepthDriver's local merge trio was the placeholder for the
coupled form; this module is that form, with the trio's
hand-kept registry replaced by the surface declarations
the commit-time hook and the verify read read
(:mod:`gameright.core.cisetup`'s surface detection and
renderable set), so a surface that joins the commit-time
renders joins this machinery by the same act.

Three parts, one command (``gameright setup merge-driver``):

- **The driver proper** — a git merge driver, wired once per
  clone by ``--install``: ``.gitattributes`` routes each
  declared generated path to it (``merge=gameright-regen``),
  and the clone's git config names the command git runs
  (``python3 -m gameright.core.mergeregen %O %A %B %L %P``).
  Invoked mid-merge, the driver never merges and never
  regenerates: a merge is still being computed when a driver
  runs, so the tree holds pre-merge sources and anything
  regenerated there would bake one side in and call it the
  merge — worse than a conflict. It leaves the file exactly
  as it was, exits non-zero so the file stands conflicted,
  and says on stderr — which git passes through, so the words
  land where the person running the merge will see them —
  which surface owns the file and what to run once the merge
  has stopped.
- **The resolver** (the default act) — run in a tree where a
  merge has stopped on conflicts. Every conflicted file a
  surface owns is regenerated from the merged tree through
  the same render dispatch the commit-time hook runs, verified
  convergent (the render runs twice; the file must settle —
  the double-render idempotence law the landing checks), and
  staged. What it refuses, it refuses in plain words and
  leaves conflicted: a file one side deleted while the other
  changed it (whether the file should exist is a person's
  decision, not the generator's); a file whose surface's
  sources are themselves still conflicted (regenerating from
  a half-merged source would bake the conflict in); a
  generator that cannot run or whose render fails; a
  regeneration that does not converge. Files no surface owns
  are listed as the person's to resolve and never touched.
- **The declarations** — :func:`surface_generated` below: per
  renderable surface, the output paths it owns, the attribute
  patterns ``--install`` writes for them, and the source
  patterns the resolver watches. The baselines surface is
  derived under its own flow: the resolver renders it with
  ``--landing-with`` naming the merge's incoming ref
  (MERGE_HEAD), the incoming side a landing derivation takes.
"""
from __future__ import annotations
from .conflicts import resolve_merges  # noqa: F401
from .driver import (
    install_driver,  # noqa: F401
    list_generated,  # noqa: F401
)
from .handler import (
    drive,  # noqa: F401
    main,  # noqa: F401
    merge_driver,  # noqa: F401
)
from .resolve import (
    _surface_digests,  # noqa: F401
    run_surface_render,  # noqa: F401
)
from .surfaces import (
    ATTRIBUTES_REL,  # noqa: F401
    BLOCK_BEGIN,  # noqa: F401
    BLOCK_END,  # noqa: F401
    BLOCK_HEADER,  # noqa: F401
    CODE_MAP_REL,  # noqa: F401
    DRIVER_NAME,  # noqa: F401
    GENERATED_DIR_REL,  # noqa: F401
    GeneratedSurface,  # noqa: F401
    PUBLISH_RENDER_KEYS,  # noqa: F401
    ROADMAP_BADGE_REL,  # noqa: F401
    ROADMAP_DOC_REL,  # noqa: F401
    ROADMAP_SOURCE_REL,  # noqa: F401
    ROUTES_REL,  # noqa: F401
    SHOWCASE_DIR_REL,  # noqa: F401
    SHOWCASE_SCRIPT_REL,  # noqa: F401
    _pattern_matches,  # noqa: F401
    _showcase_paths,  # noqa: F401
    branch_rendered,  # noqa: F401
    conflicted_paths,  # noqa: F401
    publish_rendered,  # noqa: F401
    surface_for_path,  # noqa: F401
    surface_generated,  # noqa: F401
)
