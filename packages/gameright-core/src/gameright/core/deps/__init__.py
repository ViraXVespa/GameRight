"""External dependencies: the manifests, and the ``gameright prove deps`` check.

The gameright tools shell out to external programs (git, ffmpeg, Godot, ...)
and lean on a few Python modules. Those are requirements, not optional
extras — a machine without them gets silent test skips and confusing
failures. They are declared **per toolset** (issue #96): every
distribution that invokes an external program or a non-stdlib module
bundles its own manifest as package data — per-dependency fragments,
one file per dep carrying that dep's table alone, under ``data/deps/``
inside its package (issue #2388) — declaring only the deps its own
commands need. Core's manifest is the repo-root fragment set
(``deps/*.toml``), with a byte-identical copy bundled inside this
package (``gameright/core/data/deps/*.toml``), file for file, so the
declaration travels with an installed distribution too. This
module is the reader:

- ``parse_manifest`` parses and validates one manifest file's text;
  ``read_manifest_set`` composes one owner's set from its files
  (a dep declared twice inside a set refuses by name), and
  ``manifest_paths`` resolves the set this install reads as
  core's own.
- ``load_manifests`` aggregates the manifests of the toolsets actually
  installed — core's, plus one per ``gameright.commands`` entry-point
  provider that bundles one, discovered the way the registry discovers
  its providers — and merges them: a dep several toolsets declare must
  agree on how it is found, is required when any declaring toolset
  requires it, and is in the check's universe only while a declaring
  toolset is installed. A generic-only install never hears about
  Godot; a full install is checked against everything, as before.
- ``deps_sources`` is the source set the ``prove deps`` command
  judges: that aggregate, plus the **carried manifest** — the deps
  declaration at the root of the tree the command is run in (a
  ``deps`` fragment folder, or a ``deps.toml``: a consumer tree's
  own declaration, read as it stands — the surface ``setup ci``
  detects it), merged under the same agreement rules. A tree may
  declare deps no toolset knows (its own machine facts: a program
  its workflow shells out to, a stricter floor on a shared dep);
  run in that tree, the command judges them too. A carried
  manifest that resolves to a set already in the aggregate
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
  nearest root carrying a deps declaration — the same upward walk
  that finds core's own manifest.

The resolution functions take their host seams (``which``, ``exists``,
``probe``, ...) as parameters so the tests can fixture a host instead
of depending on the real machine's tools.
"""
from __future__ import annotations

import shutil  # noqa: F401  # the host seam tests patch as deps.shutil.which
from .manifests import (
    MANIFEST_NAME as MANIFEST_NAME,  # noqa: F401
    FRAGMENT_DIR as FRAGMENT_DIR,  # noqa: F401
    KINDS as KINDS,  # noqa: F401
    CORE_OWNER as CORE_OWNER,  # noqa: F401
    CARRIED_OWNER as CARRIED_OWNER,  # noqa: F401
    _VERSION_TOKEN as _VERSION_TOKEN,  # noqa: F401
    Dep as Dep,  # noqa: F401
    DepStatus as DepStatus,  # noqa: F401
    parse_manifest as parse_manifest,  # noqa: F401
    fragment_paths as fragment_paths,  # noqa: F401
    manifest_set_at as manifest_set_at,  # noqa: F401
    read_manifest_set as read_manifest_set,  # noqa: F401
    _anchor_manifests as _anchor_manifests,  # noqa: F401
    _provider_manifest_sources as _provider_manifest_sources,  # noqa: F401
    manifest_sources as manifest_sources,  # noqa: F401
)
from .carried import (
    _source_paths as _source_paths,  # noqa: F401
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



def manifest_paths() -> tuple[Path, ...]:
    """The manifest set this install reads as core's own.

    A checkout's own set wins: walking up from this file, the
    first ancestor carrying a ``deps`` fragment folder is the
    checkout root (core lives at ``packages/gameright-core`` in
    the checkout, the set at its root), so a checkout always
    reports on its own declaration.

    A bare installed distribution has no checkout around it — no
    ancestor of the installed file holds a set — so the fallback
    is the set bundled inside the package as data
    (``gameright/core/data/deps/*.toml``, shipped via package-data
    and kept byte-identical to the checkout set, file for file,
    by a test). That is what makes ``prove deps`` work for
    installed users at all.

    If even the bundle is missing (a broken install), the
    historical walk-up answer is returned — the folder the bundle
    would stand in — so the failure names the place that was
    expected instead of a misleading one.
    """
    from . import manifests

    here = Path(__file__).resolve()
    for parent in here.parents:
        found = manifests.fragment_paths(parent)
        if found:
            return found
    # This facade is the package's __init__, one level below where
    # deps.py stood; a test may point __file__ at a plain deps.py path.
    base = here.parent.parent if here.name == "__init__.py" else here.parent
    bundled = manifests.fragment_paths(base / "data")
    if bundled:
        return bundled
    return (base.parents[1] / manifests.FRAGMENT_DIR,)
