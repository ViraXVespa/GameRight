"""The steps every generated CI job shares.

The setup prefix of :mod:`gameright.core.ciworkflow`'s jobs,
split out along its seam (the file-cap extract): a run step's
literal-block-scalar rendering, the pip download cache, the
install, the resolved-version report, and the job header
(runs-on + steps opening) every job stands on. What a job
checks lives in ciworkflow; how every job sets up lives here.
"""
from __future__ import annotations


def _job_setup_steps() -> list[str]:
    """A job's header and setup steps: the runner, the steps
    opening, checkout, Python, and the shared pip-cache /
    install / version-report steps. Every generated job —
    ciworkflow's checks and cisetup's auto-render alike —
    opens with exactly these lines; what differs between jobs
    (the ``if:`` guard above them, the check steps below) stays
    with the job's own builder."""
    return [
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - uses: actions/checkout@v4",
        "      - uses: actions/setup-python@v5",
        "        with:",
        '          python-version: "3.12"',
        *_pip_cache_step(),
        *_install_step(),
        *_version_step(),
    ]


def _run_lines(command: str) -> list[str]:
    """A step's ``run`` lines: the command as a literal block
    scalar — never a plain scalar (ciworkflow's docstring
    tells why, issue #272).
    """
    return ["        run: |", *[f"          {line}" for line in command.splitlines()]]


def _install_step() -> list[str]:
    # The install is unpinned (issue #392): the latest
    # published gameright, whatever that is when the job runs.
    # The metapackage exact-pins its own closure, so "latest"
    # names one coherent release, never a mix of versions.
    return [
        "      - name: Install gameright (latest)",
        *_run_lines("python3 -m pip install gameright"),
    ]


def _version_step() -> list[str]:
    # Provenance replaces the pin (issue #392): latest-always
    # means a run's substrate is whatever resolved that day, so
    # every job names it — in the log and the step summary —
    # before its check runs. A job that cannot name the version
    # it resolved fails here rather than proving against an
    # unnamed substrate.
    script = "\n".join(
        [
            "resolved=\"$(python3 -m pip show gameright | grep '^Version:' | cut -d ' ' -f 2)\"",
            'if [ -z "$resolved" ]; then',
            '  echo "The installed gameright version could not be named, so this run proves against nothing it can cite." >&2',
            "  exit 1",
            "fi",
            'echo "gameright $resolved — the latest published release, resolved at run time"',
            "{",
            '  echo "## gameright $resolved"',
            '  echo "This job installed the latest published gameright at run time and proves against $resolved (issue #392: provenance replaces the pin)."',
            '} >> "$GITHUB_STEP_SUMMARY"',
        ]
    )
    return [
        "      - name: Report the installed gameright version",
        *_run_lines(script),
    ]


def _pip_cache_step() -> list[str]:
    # The pip download cache (issue #332), re-derived for the
    # unpinned install (issue #392): the pin was the cache's
    # input identity, and there is no pin anymore — the input
    # is "the latest release", which no key can name in
    # advance. The key therefore names a rolling cache: unique
    # per run, so every run saves a fresh copy, with the
    # restore-keys prefix restoring the most recent one. What
    # is cached is only pip's own HTTP cache — entries keyed by
    # download URL, which pip revalidates against the index on
    # every install — so a restored cache can speed a download
    # but can never decide which version installs: the index
    # decides that at run time, and the version step after the
    # install names what resolved.
    return [
        "      - name: Restore the pip download cache",
        "        uses: actions/cache@v4",
        "        with:",
        "          path: ~/.cache/pip",
        "          key: pip-${{ runner.os }}-gameright-${{ github.run_id }}",
        "          restore-keys: |",
        "            pip-${{ runner.os }}-gameright-",
    ]
