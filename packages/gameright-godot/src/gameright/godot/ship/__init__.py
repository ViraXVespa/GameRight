"""``gameright ship``: release exports and publishing, rebuilt from release.py.

The tools audit assigns the demo's release.py to the ship group minus
the week ritual: ``gameright ship`` = release's web export / Pages.
Since issue #112 the group serves the tree's *declared target*: a
``ship`` section in design/routes.yaml (see
``gameright.core.found.ship_config``) names pages (the Web/Pages
flow below, the default a demo-era tree gets undeclared) or itch
(platform builds for itch.io channels, modelled on the game repo's
protocol/itch-ship-pipeline.md). Since issue #154 a pages tree can
instead declare a *content source* (``source:`` in the same
section): a folder holding a static site, which the export
assembles into the publish folder as it stands — no Godot steps —
for trees whose Pages site is content (docs, a showroom, a project
page) rather than a game build. The declaration is the whole
switch: a site folder merely existing in a tree changes nothing.
Upload itself is deliberately NOT
part of either path: the itch path ends at the verified, zipped
upload unit plus a printed release-time summary — no tooling holds
the itch account. What is NOT ported, deliberately:

- week-start / week-pin / ci-archive — the Grok Build week system
  stays with the game repos (decision 16); this repo versions
  independently and has no weeks.
- archives — archives stay with the demo repo (decision 10); the new
  game has no archive system.
- release.py changelog — superseded by ``gameright doc changelog``.
- graphs — the demo's published code graphs (the game.html group
  map, the tools.html route map, and their data bundles) are
  game-specific, not portable tooling (Vira's ruling, 2026-12-07).
  Each game repo owns its own graph generation: the frozen demo
  keeps its existing pipeline, and the new game will build its own
  when it needs one. That ruling also settles the graphs' file-level
  pages (game-full.html, tools-full.html) and the tools health
  bundle — game-side concerns, not a deferred batch of this repo.

The batch, mirroring the demo's Pages pipeline (pages.yml):

    mips        enable texture mipmaps on 3D world imports (the
                pre-export flip the export step depends on), over
                the folders the tree's ship section declares as
                mip_dirs — or, undeclared, the default folders the
                command names (assets/sprites, assets/tiles,
                assets/props, assets/fx)
    export      the export for the tree's declared target. Pages:
                mips, import, export, postexport, run in a
                scratch copy of the tree so the tree itself is
                never written (the demo's export-web, minus
                --archives) — or, when the
                tree declares a content source, the assembly of
                that folder into the publish folder, stamped with
                a content build id, no Godot steps at all. Itch:
                import, export the configured preset, verify the
                promised artifacts, stamp the version, and with
                --zip pack the upload unit — the tree itself is
                never patched.
    check       prove the tree's declared target is ready to
                export: config, preset, Godot binary, export
                templates for its version, that version against
                the engine project.godot names, version source — or,
                for a declared content site, the declaration
                itself: the source folder, its files, its index
                page
    postexport  stamp a Web export: build id from the binary,
                cache-busted shell, notes script, and the streamed
                music the tree's ship section declares (or --music
                names) copied in — a tree that declares no music
                stamps without it and says so (pages target only —
                refused on an itch tree)
    notes       copy version/changelog JSON onto a Pages site as
                loose data files plus a notes.js payload
                (pages target only — refused on an itch tree)

Writers take ``--root`` like the look group; a tree that lacks what a
command needs degrades to plain-words INFO with exit 0, except where
shipping the result would be a genuine defect (a postexport stamp
missing music the tree declared, an export step that fails) — those
are FAIL, in plain words.
"""
from __future__ import annotations
from .check import (
    build_ship_check,  # noqa: F401
    check_command,  # noqa: F401
)
from .content import run_export_content  # noqa: F401
from .export import run_export  # noqa: F401
from .export_command import export_command  # noqa: F401
from .itch import (
    _godot_templates_version,  # noqa: F401
    parse_preset_details,  # noqa: F401
)
from .itch_export import run_export_itch  # noqa: F401
from .mips import (
    DEFAULT_MIP_DIRS,  # noqa: F401
    MIP_FLAG,  # noqa: F401
    MIP_ON,  # noqa: F401
    apply_mips,  # noqa: F401
    build_mips,  # noqa: F401
    mips_command,  # noqa: F401
)
from .notes import (
    notes_command,  # noqa: F401
    publish_notes,  # noqa: F401
)
from .presets import parse_presets  # noqa: F401
from .stamp import (
    DATA_FETCH,  # noqa: F401
    NOTES_SCRIPT,  # noqa: F401
    NO_MUSIC_LINE,  # noqa: F401
    _version_label,  # noqa: F401
    postexport_command,  # noqa: F401
    stamp_export,  # noqa: F401
)
