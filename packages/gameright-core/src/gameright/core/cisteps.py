"""The steps every generated CI job shares.

The setup prefix of :mod:`gameright.core.ciworkflow`'s jobs,
split out along its seam (the file-cap extract): a run step's
literal-block-scalar rendering, the pip download cache, the
install, the resolved-version report, and the job header
(runs-on + steps opening) every job stands on. What a job
checks lives in ciworkflow; how every job sets up lives here.

A tree's form (issue #806, :mod:`gameright.core.ciform`)
varies the prefix: the published form installs the latest
published gameright and reports what resolved; the coupled
form checks the declared partner out beside the tree and
installs its toolsets editable from that checkout through
the tree's own coupling tool, so the job judges with the
partner's live main, and its version report names the
partner's core dist. A guard-gated job's prefix is the same
steps under the gate: each step after the checkout carries
the gate's condition, so a not-touched surface installs
nothing.
"""
from __future__ import annotations

from .ciform import COUPLING_TOOL_REL, CoupledForm

# The condition a guard-gated job's post-gate steps carry:
# they run only when the gate found the surface touched.
GATE_IF = "        if: steps.gate.outputs.run == 'true'"


def _run_lines(command: str) -> list[str]:
    """A step's ``run`` lines: the command as a literal block
    scalar — never a plain scalar (ciworkflow's docstring
    tells why, issue #272).
    """
    return ["        run: |", *[f"          {line}" for line in command.splitlines()]]


def _checkout_step(depth: int | None = None) -> list[str]:
    """The checkout step: plain, or at a declared depth.

    A gated job checks out at depth 2 (the gate's three-dot
    diff needs the merge commit and its first parent); the
    coupled form's diff-driven jobs keep the full history
    (their checks are genuine reads of it).
    """
    if depth is None:
        return ["      - uses: actions/checkout@v4"]
    return [
        "      - uses: actions/checkout@v4",
        "        with:",
        f"          fetch-depth: {depth}",
    ]


def _setup_python_step(form: CoupledForm | None) -> list[str]:
    """The Python step, in the tree's form.

    The published form fixes the generator's standing
    interpreter and leaves caching to the pip-cache step
    below. The coupled form runs the interpreter the tree
    declares (its coupling declaration's [ci] table, or the
    standing default) and caches pip through setup-python,
    keyed on the tree's coupling tool — the install's input
    identity, since the install is the coupling setup
    itself.
    """
    if form is None:
        return [
            "      - uses: actions/setup-python@v5",
            "        with:",
            '          python-version: "3.12"',
        ]
    return [
        "      - uses: actions/setup-python@v5",
        "        with:",
        f'          python-version: "{form.python}"',
        "          cache: pip",
        f"          cache-dependency-path: {COUPLING_TOOL_REL}",
    ]


def _partner_checkout_step(form: CoupledForm) -> list[str]:
    """The coupled form's second checkout: the partner,
    at its declared branch, beside the tree — the coupling's
    CI form (the pattern's protocol): CI has no standing
    checkouts, so the workflow instantiates the shape
    transiently, and the install below runs from it.
    """
    return [
        "      - uses: actions/checkout@v4",
        "        with:",
        f"          repository: {form.repository}",
        f"          ref: {form.branch}",
        f"          path: {form.checkout_path}",
    ]


def _install_step(form: CoupledForm | None = None) -> list[str]:
    if form is not None:
        # The coupled install: the tree's own coupling tool
        # installs the partner's declared packages editable
        # from the checkout above, into the job's interpreter
        # (--current), writing no per-clone config
        # (--no-config). No published copy is installed: the
        # coupled tree is the substrate the checks judge
        # with, exactly as on a coupled workstation.
        return [
            "      - name: Install gameright (coupled tree)",
            *_run_lines(
                f"python3 {COUPLING_TOOL_REL} setup "
                f"--partner-path {form.checkout_path} "
                "--current --no-config"
            ),
        ]
    # The install is unpinned (issue #392): the latest
    # published gameright, whatever that is when the job runs.
    # The metapackage exact-pins its own closure, so "latest"
    # names one coherent release, never a mix of versions.
    return [
        "      - name: Install gameright (latest)",
        *_run_lines("python3 -m pip install gameright"),
    ]


def _version_step(form: CoupledForm | None = None) -> list[str]:
    if form is not None:
        # The coupled report names the partner's core dist:
        # the partner's packages release together, so its
        # version is the coupled tree's — the substrate's
        # identity, named before any check runs, the same
        # provenance discipline as the published form's.
        script = "\n".join(
            [
                f"version=$(python3 -m pip show {form.version_dist} | sed -n 's/^Version: //p')",
                'if [ -z "$version" ]; then',
                '  echo "The installed gameright version could not be named; a check that cannot name the version it judges with must not pass."',
                "  exit 1",
                "fi",
                'echo "gameright $version"',
                'echo "gameright $version" >> "$GITHUB_STEP_SUMMARY"',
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
    form: CoupledForm | None,
    *,
    checkout_depth: int | None = None,
    full_history: bool = False,
) -> list[list[str]]:
    """A job's setup prefix as step chunks, in chain order:
    checkout, Python, the cache (published form only), the
    partner checkout (coupled form only), the install, the
    version report. The coupled form's Python step carries
    its own pip cache, so no separate cache step stands in
    it — the chunk sets are the two forms' prefixes, and the
    gated variant below conditions every chunk after the
    checkout.
    """
    chunks = [
        _checkout_step(0 if full_history else checkout_depth),
        _setup_python_step(form),
    ]
    if form is None:
        chunks.append(_pip_cache_step())
    else:
        chunks.append(_partner_checkout_step(form))
    chunks.append(_install_step(form))
    chunks.append(_version_step(form))
    return chunks


def _flatten(chunks: list[list[str]]) -> list[str]:
    """Flatten step chunks to lines, in chain order."""
    lines: list[str] = []
    for chunk in chunks:
        lines += chunk
    return lines


def _job_setup_steps(
    form: CoupledForm | None = None,
    *,
    full_history: bool = False,
) -> list[str]:
    """A job's header and setup steps: the runner, the steps
    opening, and the setup prefix in the tree's form. Every
    generated job — ciworkflow's checks and cisetup's
    auto-render alike — opens with exactly these lines; what
    differs between jobs (the ``if:`` guard above them, the
    check steps below) stays with the job's own builder.
    ``full_history`` is the coupled form's diff-driven jobs:
    their checks read git history itself, so the checkout
    keeps it whole.
    """
    return [
        "    runs-on: ubuntu-latest",
        "    steps:",
        *_flatten(_setup_chunks(form, full_history=full_history)),
    ]


def _post_gate_steps(form: CoupledForm | None = None) -> list[str]:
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
