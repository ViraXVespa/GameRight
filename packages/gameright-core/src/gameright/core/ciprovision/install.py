from __future__ import annotations
from ..cisteps import _run_lines
from .read import APT_RECIPES, BREW_RECIPES, Provisioning
from .steps import _conditioned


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
    macos = provisioning.platform == "macos"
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
        # The fetch's platform form (issues #946, #2295):
        # the archive and binary names are the platform's
        # own (win64 on windows, macos.universal on macos,
        # linux.x86_64 elsewhere); the script's shape —
        # cached by version, verified against the release's
        # checksums, installed at the layout the tools
        # discover — is one form. The macOS runner carries
        # no sha512sum and no GNU install, so its script
        # checks with shasum and keeps the Godot.app bundle
        # whole, the layout its home glob reads.
        if macos:
            archive_name = f"Godot_v{version}-stable_macos.universal.zip"
            binary_name = "Godot.app/Contents/MacOS/Godot"
            checksum = 'grep "  $archive\\$" SHA512-SUMS.txt | shasum -a 512 -c -'
            place = ['rm -rf "$install_dir/Godot.app"', 'mv Godot.app "$install_dir/"']
        else:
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
            checksum = 'grep "  $archive\\$" SHA512-SUMS.txt | sha512sum -c -'
            place = [f'install -m 0755 "{binary_name}" "$install_dir/"']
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
                checksum,
                'unzip -q "$archive"',
                *place,
                f'echo "GODOT_BIN=$install_dir/{binary_name}" >> "$GITHUB_ENV"',
                f'"$install_dir/{binary_name}" --version',
            ]
        )
        lines += _conditioned(
            [
                "      - name: Install Godot (deps)",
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
                "      - name: Verify the declared external deps stand on the runner (deps)",
                *_run_lines(script),
            ],
            condition,
        )
    if provisioning.apt_packages and macos:
        # The macOS form of the package install (issue
        # #2295): no apt stands on the macOS runner, so the
        # same programs are installed with Homebrew, which
        # the runner image carries. The derivation has
        # already refused a package with no Homebrew recipe.
        formulae = sorted({BREW_RECIPES[p] for p in provisioning.apt_packages})
        lines += _conditioned(
            [
                "      - name: Install the declared external deps (deps)",
                *_run_lines("brew install " + " ".join(formulae)),
            ],
            condition,
        )
    if provisioning.apt_packages and not windows and not macos:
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
                "      - name: Install the declared external deps (deps)",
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
