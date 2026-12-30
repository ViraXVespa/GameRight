"""The change-scoped provisioning derivation (issue #2844).

The tree-level derivation in :mod:`gameright.core.ciprovision.read`
derives what a tree's job provisions from the tree's own
declarations. This piece derives what one *run* provisions,
from the two inputs the run already derives: the change set
and the affected-tests selection. Suite selection has always
scoped which suites run; until this read stood, the tests
job's provisioning scoped to nothing — every change paid the
whole environment (the Godot archive fetch, the apt chain,
the conditional-deps exercise over every declared set)
before its selected suites started. The specimen on the
card: a gameright-signal-only change whose job installed
Godot and sat in the exercise past a minute.

The derivation, per ground:

- **Godot** provisions iff a selected suite's owning
  toolset declares the godot program *required* — the
  ownership read from the tree's deps manifests
  (:func:`...read.tree_manifest_sources` and the deps
  system's manifest read; a suite stands under its owner's
  test-root prefixes, the carried manifest owning the root
  tests and the core package's). The carried and core
  declarations of godot are optional, and their own text
  names the degradation (the gd-load fingerprint reads
  'absent', and everything else works); gameright-prove's
  is optional the same way (its platform case reports
  UNRUNNABLE). Only gameright-godot's and
  gameright-godot-shot's declarations are required, for
  their own gates — a selection naming their suites
  provisions the fetch, a selection naming none stands
  it down.
- **The exercise's sets** are the declared sets whose
  gated suites stand in the selection (the conddeps
  scan's own derivation), plus the sets of a distribution
  whose declaration the change itself touches — a
  pyproject or a deps manifest named in the change set,
  the declaration-surface input the exercise's gate has
  read since issue #2206. A change naming the conddeps
  machinery itself, or a declaration this read cannot
  place, opens every set: the machinery judges all of
  them, and an unplaceable ground is not a ground for
  standing any of them down.
- **The apt chain** provisions iff a consumer stands in
  the run: a suite in the selection, or a gated suite of
  an exercised set, whose owner's manifest declares a
  program the apt recipes provide — the consumption read
  issue #2211's gate derives, joined with the exercised
  sets' suites. This replaces that gate's blanket
  *exercise => apt* implication with the finer read of
  the same derivation: an exercise over sets whose
  suites consume no apt program no longer drags the
  chain behind it.
- **The stood-down programs** are the programs a gated
  step stood down (today: godot alone). The deps proof
  reads them as stood down on this derivation, never as
  missing — the issue #2211 form, which this read must
  not reintroduce for Godot: a change opening the apt
  chain with Godot stood down would otherwise fail the
  job on a required dep no running suite consumes.

The bias, stated once for every gate this read feeds: a
step whose need the derivation cannot settle provisions.
Any read this derivation cannot make — no selection
stands, a declaration unreadable, the change set itself
unreadable — returns the full form (Godot provisioned,
every set exercised, the chain open), with the failure
named in the returned account. A step skipped wrongly
fails suites opaquely, or worse, lets them skip silently;
a step run needlessly costs seconds. A stand-down is
therefore earned only by a positive read that no selected
suite consumes the step's ground.

The seam with issue #2801 (environment-resolved torch for
the gist extra): this read scopes *which sets* the
exercise covers in a run; it does not touch how a set's
specs resolve. Sets are named by their declarations'
identity (distribution and extra), which the resolution
does not move, so the scoped exercise reads the resolved
sets unchanged when that course lands.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from ..deps import CARRIED_OWNER, read_manifest_set
from .read import APT_RECIPES, GODOT_DEP, tree_manifest_sources

#: The conddeps machinery's own path prefix: a change
#: naming it re-opens every declared set (issue #2206's
#: declaration-surface rule, kept).
CONDDEPS_PREFIX = "packages/gameright-prove/src/gameright/prove/conddeps/"


@dataclass(frozen=True)
class ChangeProvisioning:
    """One run's provisioning set, derived from its
    change set and its selection."""

    godot: bool
    #: The declared sets the exercise covers, by their
    #: own names (``gameright-signal[postgres]`` form);
    #: None names every declared set.
    exercise_sets: tuple[str, ...] | None
    apt: bool
    #: Programs the run's gated steps stood down, for
    #: the deps proof's stood-down read.
    stood_down: tuple[str, ...]
    #: The derivation's account, one line per gate, in
    #: plain words — the gate step prints them verbatim.
    lines: tuple[str, ...]


def full_provisioning(reason: str) -> ChangeProvisioning:
    """The full form: every gate open, the reason named.
    The bias's standing shape — a read that cannot be
    made provisions, and says why."""
    return ChangeProvisioning(
        godot=True,
        exercise_sets=None,
        apt=True,
        stood_down=(),
        lines=(
            "The provisioning derivation provisions in full: "
            f"it could not read the change set ({reason}), and "
            "a judge that cannot read stands down in favour "
            "of the run.",
        ),
    )


def _declaration_surfaces(changed: list[str]) -> list[str]:
    """The change set's declaration surface, in issue
    #2206's standing rule: any deps manifest, any
    pyproject, the conddeps machinery itself."""
    return [
        name
        for name in changed
        if (
            name.endswith(".toml") and Path(name).parent.name == "deps"
        )
        or name.endswith("pyproject.toml")
        or name.startswith(CONDDEPS_PREFIX)
    ]


def read_change_provisioning(
    root: Path,
    changed: list[str] | None,
    selection: set[str] | None,
) -> ChangeProvisioning:
    """Derive one run's provisioning set.

    ``selection`` is the affected derivation's selected
    test roots; None names that no selection stands (the
    push / dispatch form), which provisions in full, as
    the job always has. Any read this derivation cannot
    make returns the full form with the failure named —
    the bias stated in the module's account.
    """
    if changed is None or selection is None:
        return full_provisioning("no selection stands for this run")
    try:
        return _derive(root, changed, selection)
    except Exception as exc:  # the bias: unreadable provisions
        return full_provisioning(str(exc))


def _derive(
    root: Path, changed: list[str], selection: set[str]
) -> ChangeProvisioning:
    # Deferred: the conddeps and affected derivations live
    # in gameright-prove, federated beside core in every
    # environment this read runs in (the CI job's stage-1
    # install carries both); the judge dispatch keeps the
    # same deferred form for the same federation.
    from gameright.prove.affectedrun import (
        _suite_of,
        all_test_files,
        load_declaration,
    )
    from gameright.prove.conddeps.declarations import (
        Attribution,
        read_distributions,
    )
    from gameright.prove.conddeps.scan import declared_sets, gated_suites

    decl, problem = load_declaration(root)
    if problem:
        raise RuntimeError(problem)
    dists = read_distributions(root)
    if not dists:
        raise RuntimeError(
            "no distribution declarations could be read in this tree"
        )
    attribution = Attribution(root, dists)
    sets = declared_sets(dists)
    gated_by_set: dict[str, set[str]] = {}
    for cset in sets:
        gated_by_set[cset.name] = {
            _suite_of(decl, os.path.relpath(suite, root))
            for suite in gated_suites(root, cset, attribution)
        }

    declarations = _declaration_surfaces(changed)

    # The exercise's sets: gated suites in the selection,
    # joined with the sets of a distribution whose
    # declaration the change itself touches. The
    # machinery's own change, the carried manifest's, or
    # an unplaceable declaration opens every set.
    exercise_all = False
    opened: set[str] = set()
    for cset in sets:
        if gated_by_set[cset.name] & selection:
            opened.add(cset.name)
    by_home = {str(dist.home.relative_to(root)): dist for dist in dists}
    for name in declarations:
        if name.startswith(CONDDEPS_PREFIX):
            exercise_all = True
            continue
        owner = _declaration_owner(name, by_home)
        if owner is None:
            exercise_all = True
            continue
        for cset in sets:
            if cset.dist is owner:
                opened.add(cset.name)
    exercise_sets: tuple[str, ...] | None
    if exercise_all:
        exercise_sets = None
        exercised_gated: set[str] = set()
        for suites in gated_by_set.values():
            exercised_gated |= suites
    else:
        exercise_sets = tuple(sorted(opened))
        exercised_gated = set()
        for name in opened:
            exercised_gated |= gated_by_set[name]

    # The manifest read both provisioning gates stand on:
    # (owner, its declared programs) from the tree's own
    # deps manifests.
    manifests = [
        (owner, read_manifest_set(owner, mpaths))
        for owner, mpaths in tree_manifest_sources(root)
    ]

    def prefixes_of(owner: str) -> tuple[str, ...]:
        return (
            ("tests/", "packages/gameright-core/")
            if owner == CARRIED_OWNER
            else (f"packages/{owner}/",)
        )

    # Godot: a selected suite standing under an owner
    # whose manifest declares the program required.
    godot = False
    godot_ground = ""
    for owner, manifest in manifests:
        if not any(
            d.kind == "program" and d.name == GODOT_DEP and d.required
            for d in manifest
        ):
            continue
        hits = sorted(
            suite
            for suite in selection
            if any(
                suite == prefix.rstrip("/") or suite.startswith(prefix)
                for prefix in prefixes_of(owner)
            )
        )
        if hits:
            godot = True
            godot_ground = ", ".join(hits)
            break

    # The apt chain's consumers: the selection's suites
    # and the exercised sets' gated suites, under an
    # owner declaring an apt-provided program.
    apt_suites: set[str] = set()
    for owner, manifest in manifests:
        if not any(
            d.kind == "program" and d.name in APT_RECIPES for d in manifest
        ):
            continue
        prefixes = prefixes_of(owner)
        for t in all_test_files(root, decl):
            if str(t).startswith(prefixes):
                apt_suites.add(_suite_of(decl, str(t)))
    consumers = (selection | exercised_gated) & apt_suites
    apt = bool(consumers)

    stood_down: tuple[str, ...] = () if godot else (GODOT_DEP,)

    if godot:
        godot_line = (
            "Godot provisions: the selection names suites under a "
            "toolset declaring the godot program required — "
            f"{godot_ground}."
        )
    else:
        godot_line = (
            "Godot stands down: no selected suite stands under a "
            "toolset declaring the godot program required (the "
            "gameright-godot and gameright-godot-shot manifests "
            "name the consumers), so the archive fetch's verdict "
            "stands earned on this derivation."
        )
    if exercise_sets is None:
        exercise_line = (
            "The conditional-deps exercise runs over every declared "
            "set: the change set names the exercise's own ground "
            "(its machinery, the carried declaration, or a "
            "declaration this read cannot place)."
            if declarations
            else "The conditional-deps exercise runs over every "
            "declared set."
        )
    elif exercise_sets:
        exercise_line = (
            "The conditional-deps exercise runs over the change's "
            "set alone — " + ", ".join(exercise_sets) + " — the sets "
            "whose gated suites the selection names, joined with "
            "the sets of a distribution whose declaration the "
            "change itself touches."
        )
    else:
        exercise_line = (
            "The conditional-deps exercise stands down: the change "
            "set names no declaration surface (no pyproject.toml, "
            "no deps declaration, not the conddeps machinery) and "
            "the selection names no suite gated on a declared set, "
            "so its verdict on the declared sets stands earned on "
            "identical inputs."
        )
    if apt:
        apt_line = (
            "The apt chain runs: suites in this run consume an "
            "apt-provided program — " + ", ".join(sorted(consumers)) + "."
        )
    else:
        apt_line = (
            "The apt chain stands down: no suite in this run — "
            "neither a selected suite nor an exercised set's gated "
            "suite — consumes an apt-provided program (the tree's "
            "deps manifests name these suites as the consumers: "
            + (", ".join(sorted(apt_suites)) or "none")
            + "), so no suite in this run shells out to what the "
            "chain installs; the deps proof's verdict on those "
            "programs stands earned on this derivation."
        )
    return ChangeProvisioning(
        godot=godot,
        exercise_sets=exercise_sets,
        apt=apt,
        stood_down=stood_down,
        lines=(godot_line, exercise_line, apt_line),
    )


def _declaration_owner(name: str, by_home: dict):
    """The distribution a declaration belongs to, by its
    path: a pyproject at a distribution's home, or a deps
    manifest under its tree. The carried (tree-root)
    declaration and anything unplaceable return None —
    the caller opens every set on them."""
    if name.endswith("pyproject.toml"):
        return by_home.get(str(Path(name).parent))
    parts = Path(name).parts
    if len(parts) >= 2 and parts[0] == "packages":
        for home, dist in by_home.items():
            if name.startswith(home + "/"):
                return dist
    return None
