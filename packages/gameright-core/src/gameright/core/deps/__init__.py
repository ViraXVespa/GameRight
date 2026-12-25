"""External dependencies: the manifests, and the ``gameright prove deps`` check.

The gameright tools shell out to external programs (git, ffmpeg, Godot, ...)
and lean on a few Python modules. Those are requirements, not optional
extras — a machine without them gets silent test skips and confusing
failures. They are declared **per toolset** (issue #96): every
distribution that invokes an external program or a non-stdlib module
bundles its own ``deps.toml`` as package data (``data/deps.toml``
inside its package), declaring only the deps its own commands need.
Core's manifest is the repo-root ``deps.toml``, with a byte-identical
copy bundled inside this package (``gameright/core/data/deps.toml``)
so the declaration travels with an installed distribution too. This
module is the reader:

- ``parse_manifest`` parses and validates one manifest's text
  (``manifest_path`` resolves the manifest this install reads as
  its own).
- ``load_manifests`` aggregates the manifests of the toolsets actually
  installed — core's, plus one per ``gameright.commands`` entry-point
  provider that bundles one, discovered the way the registry discovers
  its providers — and merges them: a dep several toolsets declare must
  agree on how it is found, is required when any declaring toolset
  requires it, and is in the check's universe only while a declaring
  toolset is installed. A generic-only install never hears about
  Godot; a full install is checked against everything, as before.
- ``deps_sources`` is the source set the ``prove deps`` command
  judges: that aggregate, plus the **carried manifest** — the
  ``deps.toml`` at the root of the tree the command is run in, a
  consumer tree's own declaration (the surface ``setup ci``
  detects), merged under the same agreement rules. A tree may
  declare deps no toolset knows (its own machine facts: a program
  its workflow shells out to, a stricter floor on a shared dep);
  run in that tree, the command judges them too. A carried
  manifest that resolves to a manifest already in the aggregate
  (core's own, when the command runs inside a gameright checkout)
  is not a second source — it is already judged, under its own
  owner.
- ``check_all`` resolves every entry against a host (PATH, env vars, a
  pinned home install, the running interpreter) and reports found /
  missing, with a version where one is cheap to probe.
- ``find_program`` is the one resolver the tools call at run time:
  given a dep's name (and an optional caller-named explicit path), it
  returns the binary to run, driven by the same aggregated manifest
  entry ``check_all`` reports on — so what `prove deps` finds is what
  the gates actually run. It replaces the per-toolset Godot discovery
  copies that had diverged by step 5 (see the function).
- The ``deps`` handler is the ``gameright prove deps`` command: plain-words
  lines per dep, FAIL while any *required* dep is missing. The tree
  whose carried manifest it judges is the one ``--root`` names, or
  the one found by walking up from the working directory for the
  nearest ``deps.toml`` — the same upward walk that finds core's
  own manifest.

The resolution functions take their host seams (``which``, ``exists``,
``probe``, ...) as parameters so the tests can fixture a host instead
of depending on the real machine's tools.
"""
from __future__ import annotations

import shutil  # noqa: F401  # the host seam tests patch as deps.shutil.which
from .manifests import (
    MANIFEST_NAME as MANIFEST_NAME,  # noqa: F401
    KINDS as KINDS,  # noqa: F401
    CORE_OWNER as CORE_OWNER,  # noqa: F401
    CARRIED_OWNER as CARRIED_OWNER,  # noqa: F401
    _VERSION_TOKEN as _VERSION_TOKEN,  # noqa: F401
    Dep as Dep,  # noqa: F401
    DepStatus as DepStatus,  # noqa: F401
    parse_manifest as parse_manifest,  # noqa: F401
    _anchor_manifest as _anchor_manifest,  # noqa: F401
    _provider_manifest_sources as _provider_manifest_sources,  # noqa: F401
    manifest_sources as manifest_sources,  # noqa: F401
)
from .carried import (
    _carried_source as _carried_source,  # noqa: F401
    deps_sources as deps_sources,  # noqa: F401
    _STRUCTURAL_FIELDS as _STRUCTURAL_FIELDS,  # noqa: F401
    _join_prose as _join_prose,  # noqa: F401
    merge_manifests as merge_manifests,  # noqa: F401
    load_manifests as load_manifests,  # noqa: F401
)
from .probe import (
    _version_tuple as _version_tuple,  # noqa: F401
    _below_floor as _below_floor,  # noqa: F401
    _default_probe as _default_probe,  # noqa: F401
    _default_exists as _default_exists,  # noqa: F401
    _default_module_version as _default_module_version,  # noqa: F401
    _resolve_program as _resolve_program,  # noqa: F401
    find_program as find_program,  # noqa: F401
)
from .check import (
    check_dep as check_dep,  # noqa: F401
    check_all as check_all,  # noqa: F401
    deps as deps,  # noqa: F401
)

from pathlib import Path



def manifest_path() -> Path:
    """The deps.toml to read.

    A checkout's own manifest wins: walking up from this file, the
    first ``deps.toml`` found is the checkout root's (core lives at
    ``packages/gameright-core`` in the checkout, the manifest at its
    root), so a checkout always reports on its own declaration.

    A bare installed distribution has no checkout around it — no
    ancestor of the installed file holds a manifest — so the fallback
    is the copy bundled inside the package as data
    (``gameright/core/data/deps.toml``, shipped via package-data and
    kept byte-identical to the checkout manifest by a test). That is
    what makes ``prove deps`` work for installed users at all.

    If even the bundle is missing (a broken install), the historical
    walk-up result is returned, so the failure names the path that
    was expected instead of a misleading one.
    """
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / MANIFEST_NAME).is_file():
            return parent / MANIFEST_NAME
    # This facade is the package's __init__, one level below where
    # deps.py stood; a test may point __file__ at a plain deps.py path.
    base = here.parent.parent if here.name == "__init__.py" else here.parent
    bundled = base / "data" / MANIFEST_NAME
    if bundled.is_file():
        return bundled
    return base.parents[1] / MANIFEST_NAME
