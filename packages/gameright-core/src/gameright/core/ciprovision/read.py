from __future__ import annotations
from pathlib import Path
from typing import NamedTuple
from .. import platformfact
from ..deps import (
    CARRIED_OWNER,
    manifest_set_at,
    merge_manifests,
    read_manifest_set,
)


# The Godot pin the declarations themselves name: every
# manifest's `get` prose for the godot dep reads "the game
# repos pin 4.8", and the repo's provisioned CI carries
# the same pin as its GODOT_VERSION. (The frozen demo
# alone stands on 4.7.2, its explicitly selected legacy;
# no declaration names that engine as the pin.) The
# generator names it once, here, so the generated fetch
# and its cache key cite one value.
GODOT_VERSION = "4.8"


# The dep whose provisioning is the pinned binary fetch
# rather than a package install.
GODOT_DEP = "godot"


# The tree's declared Python requirements file (issue
# #1435): the requirements.txt at the tree's root, the
# file the tree's own CI and venv install from. Its
# standing in the tree is the declaration; the derivation
# reads it the way it reads the deps manifests — from
# the tree, never from the generating machine.
REQUIREMENTS_NAME = "requirements.txt"


# Programs the GitHub ubuntu runner image already carries:
# the job provisions around them, never for them. (The
# interpreter is setup-python's office, and `python`-kind
# deps never reach this table at all.)
STOCK_PROGRAMS = frozenset({"git", "gh"})


# Declared program -> the apt package that provides it.
# Keyed by dep name — the declaration's identity — and the
# package set the derivation emits is exactly the packages
# these recipes name for the tree's aggregate.
APT_RECIPES = {
    "ffmpeg": "ffmpeg",
    "ffprobe": "ffmpeg",
    "tesseract": "tesseract-ocr",
    "xvfb-run": "xvfb",
    "fc-match": "fontconfig",
}

# The apt package -> the Homebrew formula that provides the
# same programs on a macOS runner (issue #2295). Every
# package APT_RECIPES names for a program that applies on
# macOS stands here; xvfb is Linux-only and never reaches it.
BREW_RECIPES = {
    "ffmpeg": "ffmpeg",
    "tesseract-ocr": "tesseract",
    "fontconfig": "fontconfig",
}


class Provisioning(NamedTuple):
    """The affected-tests job's provisioning, derived from
    a tree's deps aggregate: the apt packages to install,
    the Godot pin to fetch (None when no godot program is
    declared), and the declared programs no recipe covers
    (optional ones — named in the setup report, never
    silently dropped). The platform is the tree's recorded
    platform (issue #946): the steps take its form — on
    windows the Godot fetch names the win64 archive and
    the apt install becomes a verification that the
    declared programs stand on the runner, there being
    no apt on that platform to install them with. The
    requirements file is the tree's declared Python
    requirements (issue #1435): its root-relative path,
    or None where the tree carries none — the job
    installs it before the run, the suites' own
    environment, which the gameright install cannot
    carry."""

    apt_packages: tuple[str, ...]
    godot_version: str | None
    unprovisioned: tuple[str, ...]
    platform: str = "linux"
    requirements: str | None = None

    @property
    def steps_stand(self) -> bool:
        """Whether any provisioning step is emitted: an
        aggregate with nothing to install emits the job
        exactly as it stood before this derivation."""
        return bool(
            self.apt_packages or self.godot_version or self.requirements
        )


EMPTY_PROVISIONING = Provisioning((), None, ())


def tree_manifest_sources(root: Path) -> list[tuple[str, tuple[Path, ...]]]:
    """(owner, manifest set) for every deps manifest the tree
    itself carries: its root declaration (the carried
    manifest, in the deps system's own naming — a ``deps``
    fragment folder, or a ``deps.toml``, read as it stands)
    plus every manifest set bundled as package data in its
    packages — the home tree's toolset manifests are the
    standing case. A consumer tree carrying only its root
    manifest provisions from that declaration alone: its
    tests are its own, and its declaration is their
    environment's record.
    """
    sources: list[tuple[str, tuple[Path, ...]]] = []
    carried = manifest_set_at(root)
    if carried:
        sources.append((CARRIED_OWNER, carried))
    for data_dir in sorted(root.glob("packages/*/src/**/data")):
        found = manifest_set_at(data_dir)
        if found:
            owner = data_dir.relative_to(root).parts[1]
            sources.append((owner, found))
    return sources


def read_provisioning(
    root: Path,
) -> tuple[Provisioning | None, list[str]]:
    """A tree's provisioning derivation, in
    ``read_baseline_bases``' shape: the spec, or None with
    plain-words problems — an unreadable manifest, an
    aggregate whose declarations structurally disagree
    (the deps system's own refusal, carried through), or a
    required program the generator carries no recipe for.
    The caller folds the problems into its own refusal, so
    a tree whose deps cannot be read generates nothing.
    """
    # The tree's declared Python requirements (issue
    # #1435) derive beside the aggregate, not from it:
    # the file's standing at the tree's root is the
    # declaration, and a tree carrying it with no deps
    # manifest at all still provisions its install.
    requirements = (
        REQUIREMENTS_NAME if (root / REQUIREMENTS_NAME).is_file() else None
    )
    sources = tree_manifest_sources(root)
    if not sources:
        return (
            Provisioning(
                (),
                None,
                (),
                platformfact.recorded_platform(root) or "linux",
                requirements,
            ),
            [],
        )
    named = []
    problems: list[str] = []
    for owner, paths in sources:
        try:
            named.append((owner, read_manifest_set(owner, paths)))
        except ValueError as exc:
            problems.append(str(exc))
    if problems:
        return None, problems
    try:
        merged = merge_manifests(named)
    except ValueError as exc:
        return None, [str(exc)]
    platform = platformfact.recorded_platform(root) or "linux"
    apt: set[str] = set()
    godot_version: str | None = None
    unprovisioned: list[str] = []
    for dep in merged:
        # Only programs are provisioned: the interpreter is
        # the setup-python step's office, and python-module
        # deps are declared package dependencies that ride
        # the job's install step in every form.
        if dep.kind != "program":
            continue
        # A dep that declares its platforms (issue #2296)
        # is provisioned only where it applies: xvfb-run
        # stands on Linux alone, and a macOS runner has
        # nothing to install for it.
        if not dep.applies_to(platform):
            continue
        if dep.name in STOCK_PROGRAMS:
            continue
        if dep.name == GODOT_DEP:
            godot_version = GODOT_VERSION
        elif dep.name in APT_RECIPES:
            apt.add(APT_RECIPES[dep.name])
        elif dep.required:
            problems.append(
                f"the tree's deps declarations name {dep.name} as a "
                "required program, but the CI generator carries no "
                "provisioning recipe for it, so the affected-tests "
                "job would run under-provisioned — add the recipe "
                "to gameright.core.ciprovision beside the other "
                "programs' recipes, or narrow the declaration"
            )
        else:
            unprovisioned.append(dep.name)
    if platform == "macos":
        for package in sorted(apt):
            if package not in BREW_RECIPES:
                problems.append(
                    f"the tree's deps declarations name the {package} "
                    "package, but the macOS CI form carries no Homebrew "
                    "recipe for it, so the affected-tests job would run "
                    "under-provisioned — add the recipe to "
                    "gameright.core.ciprovision beside the other "
                    "packages' recipes, or narrow the declaration"
                )
    if problems:
        return None, problems
    return (
        Provisioning(
            tuple(sorted(apt)),
            godot_version,
            tuple(sorted(unprovisioned)),
            platform,
            requirements,
        ),
        [],
    )


def provisioning_field(provisioning: Provisioning | None) -> str:
    """The spec as one Found field value: the apt set, the
    Godot pin, and the unprovisioned names, each named —
    empty when the tree declares nothing to provision."""
    if provisioning is None:
        return ""
    parts = []
    if provisioning.apt_packages:
        parts.append("apt=" + ",".join(provisioning.apt_packages))
    if provisioning.godot_version:
        parts.append(f"godot={provisioning.godot_version}")
    if provisioning.requirements:
        parts.append(f"requirements={provisioning.requirements}")
    if provisioning.unprovisioned:
        parts.append(
            "unprovisioned=" + ",".join(provisioning.unprovisioned)
        )
    return ";".join(parts)
