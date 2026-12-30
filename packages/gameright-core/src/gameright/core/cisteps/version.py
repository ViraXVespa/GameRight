from __future__ import annotations
from .. import platformfact
from ..ciform import COUPLING_TOOL_REL, CiForm, CoupledForm, HomeForm
from .setup import CLASSIFY_IF, GATE_IF, _checkout_step, _install_step, _partner_checkout_step, _run_lines, _setup_python_step


def _version_step(form: CiForm = None) -> list[str]:
    if isinstance(form, CoupledForm):
        # The coupled report names the partner tree itself
        # (GR #2924): no install stands to interrogate, so the
        # version is read from the partner checkout's own
        # declaration — the pyproject naming version_dist,
        # scanned across the checkout's root and packages/* —
        # and the head from the checkout's git, both named
        # before any check runs, the same provenance discipline
        # as the published form's. Either unnamed fails the
        # job: a check that cannot name the tree it judges
        # with must not pass.
        read_version = (
            "import pathlib, sys, tomllib; "
            "root = pathlib.Path(sys.argv[1]); dist = sys.argv[2]; "
            "cands = [root / 'pyproject.toml', "
            "*sorted(root.glob('packages/*/pyproject.toml'))]; "
            "print(next((str(d['project']['version']) for p in cands "
            "if p.is_file() and (d := tomllib.loads(p.read_text(encoding='utf-8')))"
            ".get('project', {}).get('name') == dist "
            "and 'version' in d['project']), ''))"
        )
        script = "\n".join(
            [
                f"version=\"$(python3 -c '{read_version}' "
                f"{form.checkout_path} {form.version_dist})\"",
                f'head="$(git -C {form.checkout_path} rev-parse HEAD)"',
                'if [ -z "$version" ] || [ -z "$head" ]; then',
                '  echo "The coupled tree\'s version or head could not be named; a check that cannot name the tree it judges with must not pass."',
                "  exit 1",
                "fi",
                'echo "gameright $version — coupled tree at $head"',
                "{",
                '  echo "## gameright $version (coupled tree)"',
                '  echo "This job consumes the coupled checkout at $head by path and proves against that tree (GR #2924: no install stands between the tree and the checks)."',
                '} >> "$GITHUB_STEP_SUMMARY"',
            ]
        )
        return [
            "      - name: Report the coupled gameright version",
            *_run_lines(script),
        ]
    if isinstance(form, HomeForm):
        # The home report (issue #902): provenance names the
        # substrate, and the home substrate is the checkout —
        # its version (the build the install just made from
        # it) and its head. A job that cannot name either
        # fails here rather than proving against an unnamed
        # substrate: the published form's rule, carried over.
        script = "\n".join(
            [
                "resolved=\"$(python3 -m pip show gameright | grep '^Version:' | cut -d ' ' -f 2)\"",
                'head="$(git rev-parse HEAD)"',
                'if [ -z "$resolved" ] || [ -z "$head" ]; then',
                '  echo "The checkout\'s version or head could not be named, so this run proves against nothing it can cite." >&2',
                "  exit 1",
                "fi",
                'echo "gameright $resolved — built from this checkout at $head"',
                "{",
                '  echo "## gameright $resolved (this checkout)"',
                '  echo "This job installed gameright from this checkout at $head and proves against that build (issue #902: in the harness\'s own tree the judge and the judged are the same product, so the judge\'s source is the checkout itself)."',
                '} >> "$GITHUB_STEP_SUMMARY"',
            ]
        )
        return [
            "      - name: Report the installed gameright version",
            *_run_lines(script),
        ]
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


def _setup_chunks(
    form: CiForm,
    *,
    checkout_depth: int | None = None,
    full_history: bool = False,
) -> list[list[str]]:
    """A job's setup prefix as step chunks, in chain order:
    checkout, Python, the cache (published and home forms),
    the partner checkout (coupled form only), the install,
    the version report. The coupled form's Python step
    carries its own pip cache, so no separate cache step
    stands in it — the chunk sets are the forms' prefixes,
    and the gated variant below conditions every chunk
    after the checkout.
    """
    chunks = [
        _checkout_step(0 if full_history else checkout_depth),
        _setup_python_step(form),
    ]
    if isinstance(form, CoupledForm):
        chunks.append(_partner_checkout_step(form))
    else:
        chunks.append(_pip_cache_step())
    chunks.append(_install_step(form))
    chunks.append(_version_step(form))
    return chunks


def _flatten(chunks: list[list[str]]) -> list[str]:
    """Flatten step chunks to lines, in chain order."""
    lines: list[str] = []
    for chunk in chunks:
        lines += chunk
    return lines


def _runner_lines(platform: str | None = None) -> list[str]:
    """A job's runner-form lines (issue #946): the
    ``runs-on`` of the tree's recorded platform
    (platformfact.runner_form — the Linux form for
    a tree recording linux or nothing, byte-for-byte the
    line every job carried before the stated form), plus,
    where the stated form names a shell, the job-level
    ``defaults`` stating it for the job's ``run:`` steps.
    Every generated job's header opens with exactly these
    lines, whichever builder writes the job."""
    runner_form = platformfact.runner_form(platform)
    lines = [f"    runs-on: {runner_form.runs_on}"]
    if runner_form.shell is not None:
        lines += [
            "    defaults:",
            "      run:",
            f"        shell: {runner_form.shell}",
        ]
    return lines


def _job_setup_steps(
    form: CiForm = None,
    *,
    full_history: bool = False,
    platform: str | None = None,
) -> list[str]:
    """A job's header and setup steps: the runner, the steps
    opening, and the setup prefix in the tree's form. Every
    generated job — ciworkflow's checks and cisetup's
    sweep workflows alike — opens with exactly these lines; what
    differs between jobs (the ``if:`` guard above them, the
    check steps below) stays with the job's own builder.
    ``full_history`` is the coupled form's diff-driven jobs:
    their checks read git history itself, so the checkout
    keeps it whole. ``platform`` is the tree's recorded
    platform (issue #946): the runner form follows
    it, and a tree recording none generates the Linux form.
    """
    return [
        *_runner_lines(platform),
        "    steps:",
        *_flatten(_setup_chunks(form, full_history=full_history)),
    ]


def _post_gate_steps(form: CiForm = None) -> list[str]:
    """A guard-gated job's setup steps, under the gate: the
    prefix after the checkout (which the gate itself stands
    on, emitted by the job's builder at depth 2), each step
    conditioned on the gate's verdict — a not-touched
    surface installs nothing and reports no version.
    """
    lines: list[str] = []
    for chunk in _setup_chunks(form)[1:]:
        lines += [chunk[0], GATE_IF, *chunk[1:]]
    return lines


def _classified_setup_steps(
    form: CiForm = None,
    *,
    full_history: bool = False,
    platform: str | None = None,
) -> list[str]:
    """A class-gated job's header and setup steps, under
    the classification (issue #1734): the runner, the steps
    opening, and the whole setup prefix — the checkout
    included, since the classification already read the
    diff in the changes job and a stood-down job needs
    nothing from the tree — each step conditioned on the
    changes job's verdict, so a change outside the job's
    class installs nothing and reports no version. The
    job's own work steps carry the same condition at their
    builder, and its closing step reports the stood-down
    sentence when the class stands the job down.
    """
    lines = [
        *_runner_lines(platform),
        "    steps:",
    ]
    for chunk in _setup_chunks(form, full_history=full_history):
        lines += [chunk[0], CLASSIFY_IF, *chunk[1:]]
    return lines
