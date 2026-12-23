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
its root ``deps.toml`` plus every manifest bundled in its
packages, merged under the deps system's own agreement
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
  prose names 4.7.2 as the version the game repos pin, and
  the constant below is that pin, named once.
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

from pathlib import Path
from typing import NamedTuple

from . import platformfact
from .cisteps import _run_lines
from .deps import CARRIED_OWNER, MANIFEST_NAME, merge_manifests, parse_manifest

# The Godot pin the declarations themselves name: every
# manifest's `get` prose for the godot dep reads "the game
# repos pin 4.7.2", and the repo's provisioned CI carries
# the same pin as its GODOT_VERSION. The generator names
# it once, here, so the generated fetch and its cache key
# cite one value.
GODOT_VERSION = "4.7.2"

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


def tree_manifest_sources(root: Path) -> list[tuple[str, Path]]:
    """(owner, path) for every deps manifest the tree
    itself carries: its root ``deps.toml`` (the carried
    manifest, in the deps system's own naming) plus every
    manifest bundled as package data in its packages —
    the home tree's toolset manifests are the standing
    case. A consumer tree carrying only its root manifest
    provisions from that declaration alone: its tests are
    its own, and its declaration is their environment's
    record.
    """
    sources: list[tuple[str, Path]] = []
    carried = root / MANIFEST_NAME
    if carried.is_file():
        sources.append((CARRIED_OWNER, carried))
    for path in sorted(root.glob("packages/*/src/**/data/" + MANIFEST_NAME)):
        owner = path.relative_to(root).parts[1]
        sources.append((owner, path))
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
    for owner, path in sources:
        try:
            named.append(
                (owner, parse_manifest(path.read_text(encoding="utf-8")))
            )
        except (OSError, ValueError) as exc:
            problems.append(f"{path}: {exc}")
    if problems:
        return None, problems
    try:
        merged = merge_manifests(named)
    except ValueError as exc:
        return None, [str(exc)]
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
    if problems:
        return None, problems
    return (
        Provisioning(
            tuple(sorted(apt)),
            godot_version,
            tuple(sorted(unprovisioned)),
            platformfact.recorded_platform(root) or "linux",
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


def provisioning_note(provisioning: Provisioning | None) -> str | None:
    """The setup report's line for the provisioning, in the
    surface notes' voice — or None when the tree's
    aggregate declares nothing the job provisions or
    leaves unprovisioned, in which case there is nothing
    to say."""
    if provisioning is None:
        return None
    carried = []
    if provisioning.apt_packages:
        if provisioning.platform == "windows":
            carried.append(
                "verified standing on the runner, no apt "
                "form: " + ", ".join(provisioning.apt_packages)
            )
        else:
            carried.append(
                "apt: " + ", ".join(provisioning.apt_packages)
            )
    if provisioning.godot_version:
        carried.append(
            f"Godot {provisioning.godot_version} by the pinned fetch"
        )
    if (
        not carried
        and not provisioning.unprovisioned
        and not provisioning.requirements
    ):
        return None
    named = []
    if carried:
        named.append(
            "the external programs this tree's deps declarations "
            "name (" + "; ".join(carried) + ")"
        )
    if provisioning.requirements:
        named.append(
            "the tree's declared Python requirements "
            f"({provisioning.requirements})"
        )
    if named:
        line = "affected-tests: the job provisions " + " and ".join(named)
    else:
        # Only unprovisioned declarations stand (an
        # optional program no recipe covers): the lead
        # stands as it always has, the suffix names them.
        line = (
            "affected-tests: the job provisions the external "
            "programs this tree's deps declarations name"
        )
    if provisioning.requirements:
        line += (
            " before the selection runs, so the run exercises "
            "the suites in the environment they declare instead "
            "of failing on a bare runner (issues #907, #1435)"
        )
    else:
        line += (
            " before the selection runs, so the run exercises the "
            "suites' external-program tail instead of failing it on "
            "a bare runner (issue #907)"
        )
    if provisioning.unprovisioned:
        line += (
            ". Declared without a provisioning recipe, and not "
            "provisioned: "
            + ", ".join(provisioning.unprovisioned)
            + " — their commands degrade as their declarations say"
        )
    return line + "."


def _conditioned(
    step: list[str], condition: str | None
) -> list[str]:
    """A step under a condition: the condition line stands
    after the step's name line, the generated workflows'
    own placement (the carry probe's conditioned steps)."""
    if condition is None:
        return step
    return [step[0], condition, *step[1:]]


def provisioning_head(
    provisioning: Provisioning, condition: str | None = None
) -> list[str]:
    """The provisioning block's head: the runner-image step
    the apt archive cache's key reads. It stands only when
    apt packages stand — it serves the cache, and a job
    provisioning no apt package has no cache to key. Its
    duration class is the version report's (issue #259), so
    it stands with the job's other seconds-fast steps,
    ahead of the fetch it has no dependency on either way.
    """
    if not provisioning.apt_packages:
        return []
    if provisioning.platform == "windows":
        # The head serves the apt archive cache; the
        # windows form installs nothing by apt, so no
        # cache stands and no head stands (issue #946).
        return []
    return _conditioned(
        [
            "      - name: Name the runner image (for the apt cache key)",
            "        id: runner-image",
            *_run_lines(
                'echo "version=$ImageVersion" >> "$GITHUB_OUTPUT"'
            ),
        ],
        condition,
    )


def provisioning_steps(
    provisioning: Provisioning, condition: str | None = None
) -> list[str]:
    """The provisioning steps proper, in duration order
    (issue #259): the Godot fetch ahead of the apt install,
    each with its archive cache standing immediately before
    it, and the tree's declared Python requirements
    (issue #1435) last, immediately before the run. The
    scripts mirror the repo's provisioned ``tests``
    job — the archive caches keyed so a changed input
    misses outright, apt the judge of freshness, the Godot
    archive verified against the release's own checksums
    before it is trusted, cached or not.
    """
    lines: list[str] = []
    windows = provisioning.platform == "windows"
    if provisioning.godot_version:
        version = provisioning.godot_version
        lines += _conditioned(
            [
                "      - name: Restore the Godot archive cache",
                "        uses: actions/cache@v4",
                "        with:",
                "          path: ${{ runner.temp }}/godot-cache",
                f"          key: godot-${{{{ runner.os }}}}-{version}",
            ],
            condition,
        )
        # The fetch's platform form (issue #946): the
        # archive and binary names are the platform's own
        # (win64 on windows, linux.x86_64 elsewhere); the
        # script's shape — cached by version, verified
        # against the release's checksums, installed at
        # the layout the tools discover — is one form.
        archive_name = (
            f"Godot_v{version}-stable_win64.exe.zip"
            if windows
            else f"Godot_v{version}-stable_linux.x86_64.zip"
        )
        binary_name = (
            f"Godot_v{version}-stable_win64.exe"
            if windows
            else f"Godot_v{version}-stable_linux.x86_64"
        )
        script = "\n".join(
            [
                "set -euo pipefail",
                f'base="https://github.com/godotengine/godot/releases/download/{version}-stable"',
                f'archive="{archive_name}"',
                'install_dir="$HOME/.local/share/godot"',
                'cache_dir="$RUNNER_TEMP/godot-cache"',
                'mkdir -p "$install_dir" "$RUNNER_TEMP/godot" "$cache_dir"',
                'cd "$RUNNER_TEMP/godot"',
                'if [ ! -f "$cache_dir/$archive" ]; then',
                '  curl -fsSL -o "$cache_dir/$archive" "$base/$archive"',
                "fi",
                'cp "$cache_dir/$archive" "$archive"',
                'curl -fsSLO "$base/SHA512-SUMS.txt"',
                'grep "  $archive\\$" SHA512-SUMS.txt | sha512sum -c -',
                'unzip -q "$archive"',
                f'install -m 0755 "{binary_name}" "$install_dir/"',
                f'echo "GODOT_BIN=$install_dir/{binary_name}" >> "$GITHUB_ENV"',
                f'"$install_dir/{binary_name}" --version',
            ]
        )
        lines += _conditioned(
            [
                "      - name: Install Godot (deps.toml)",
                *_run_lines(script),
            ],
            condition,
        )
    if provisioning.apt_packages and windows:
        # The windows form of the apt install (issue
        # #946): no apt stands on that platform, so the
        # step verifies instead — every program the apt
        # recipes would have provided is named, and the
        # step fails naming any that does not stand on
        # the runner, in place of a job that would fail
        # later on the same absence unnamed.
        programs = sorted(
            name
            for name, package in APT_RECIPES.items()
            if package in provisioning.apt_packages
        )
        script = "\n".join(
            [
                "missing=\"\"",
                f"for program in {' '.join(programs)}; do",
                '  if ! command -v "$program" >/dev/null 2>&1; then',
                '    missing="$missing $program"',
                "  fi",
                "done",
                'if [ -n "$missing" ]; then',
                '  echo "the declared external programs do not stand on this runner:$missing — the windows form verifies the tree\'s declared programs rather than installing them (no apt stands on this platform); provision them on the runner" >&2',
                "  exit 1",
                "fi",
                f"echo \"the declared external programs stand on this runner: {' '.join(programs)}\"",
            ]
        )
        lines += _conditioned(
            [
                "      - name: Verify the declared external deps stand on the runner (deps.toml)",
                *_run_lines(script),
            ],
            condition,
        )
    if provisioning.apt_packages and not windows:
        packages = " ".join(provisioning.apt_packages)
        lines += _conditioned(
            [
                "      - name: Restore the apt package archive cache",
                "        uses: actions/cache@v4",
                "        with:",
                "          path: .apt-cache",
                "          key: apt-${{ runner.os }}-${{ steps.runner-image.outputs.version }}-"
                + "-".join(provisioning.apt_packages),
            ],
            condition,
        )
        script = "\n".join(
            [
                'mkdir -p "$GITHUB_WORKSPACE/.apt-cache"',
                "sudo apt-get update",
                'sudo apt-get install -y -o Dir::Cache::Archives="$GITHUB_WORKSPACE/.apt-cache" '
                + packages,
                'sudo chown -R "$(id -u):$(id -g)" "$GITHUB_WORKSPACE/.apt-cache"',
            ]
        )
        lines += _conditioned(
            [
                "      - name: Install the declared external deps (deps.toml)",
                *_run_lines(script),
            ],
            condition,
        )
    if provisioning.requirements:
        # The tree's own Python requirements (issue
        # #1435): the suites' environment, installed in
        # the step family the tree's own CI uses — the
        # one pip install from the declared file. It
        # stands last among the provisioning steps,
        # immediately before the run it provisions: the
        # environment is complete only when it lands.
        # Its form is the platform's own on every
        # platform — pip installs the file the same way
        # on the windows runner as on the linux one.
        lines += _conditioned(
            [
                "      - name: Install the tree's declared Python "
                f"requirements ({provisioning.requirements})",
                *_run_lines(
                    "python3 -m pip install -r "
                    + provisioning.requirements
                ),
            ],
            condition,
        )
    return lines
