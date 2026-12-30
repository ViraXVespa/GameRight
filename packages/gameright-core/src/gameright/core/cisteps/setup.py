from __future__ import annotations
from ..ciform import COUPLING_TOOL_REL, CiForm, CoupledForm, HomeForm


# The condition a guard-gated job's post-gate steps carry:
# they run only when the gate found the surface touched.
GATE_IF = "        if: steps.gate.outputs.run == 'true'"


# The condition a class-gated job's steps carry (issue
# #1734): they run only when the workflow's changes job —
# the classify job the generator emits beside the gated
# job — found the change in the job's class. The gated job
# itself always runs (issue #1416: a skipped job never
# satisfies a required check, so the classification gates
# steps inside the job, never the job).
CLASSIFY_IF = "        if: needs.changes.outputs.tests == 'true'"


# The condition the class-gated job's closing step carries:
# it stands exactly when the classification stood the
# job's steps down, and reports the stood-down sentence
# as the job's pass (issue #1416's form, from the hand
# workflow's tests job).
CLASSIFY_DOWN_IF = "        if: needs.changes.outputs.tests != 'true'"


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


def _setup_python_step(form: CiForm) -> list[str]:
    """The Python step, in the tree's form.

    The published and home forms fix the generator's
    standing interpreter and leave caching to the pip-cache
    step below. The coupled form runs the interpreter the
    tree declares (its coupling declaration's [ci] table, or
    the standing default) and caches pip through
    setup-python, keyed on the tree's coupling tool — the
    path derivation's input identity, since the coupling is
    the tool's path set itself.
    """
    if isinstance(form, CoupledForm):
        return [
            "      - uses: actions/setup-python@v5",
            "        with:",
            f'          python-version: "{form.python}"',
            "          cache: pip",
            f"          cache-dependency-path: {COUPLING_TOOL_REL}",
        ]
    return [
        "      - uses: actions/setup-python@v5",
        "        with:",
        '          python-version: "3.12"',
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


def _install_step(form: CiForm = None) -> list[str]:
    if isinstance(form, CoupledForm):
        # The coupled coupling (GR #2924): no install stands —
        # the tree's own coupling tool prints the partner's
        # path set from the checkout above, derived there from
        # the partner tree's own declarations (issue #1004),
        # and the step puts it on the job's PYTHONPATH through
        # $GITHUB_ENV, so every later step consumes the coupled
        # tree as it stands. The step names its partner
        # (--partner): the checkout path binds to that partner
        # alone, so the pass speaks only about the tree it
        # actually tried, never another partner's (issue #1004).
        # No published copy is installed either: the coupled
        # tree is the substrate the checks judge with, exactly
        # as on a coupled workstation. An empty path set fails
        # the job here — a coupling that cannot name its path
        # set judges against nothing.
        script = "\n".join(
            [
                f'paths="$(python3 {COUPLING_TOOL_REL} path '
                f"--partner-path {form.checkout_path} "
                f'--partner {form.partner_name})"',
                'if [ -z "$paths" ]; then',
                '  echo "The coupled tree\'s path set could not be named; a check that cannot name the tree it judges with must not pass."',
                "  exit 1",
                "fi",
                'echo "PYTHONPATH=$paths${PYTHONPATH:+:$PYTHONPATH}" >> "$GITHUB_ENV"',
                'echo "coupled by path: $paths"',
            ]
        )
        return [
            "      - name: Couple gameright by path (coupled tree)",
            *_run_lines(script),
        ]
    if isinstance(form, HomeForm):
        # The home install (issue #902): the checkout's own
        # build — the tree's packages and its root
        # metapackage, installed into the job's interpreter.
        # The install runs on a copy in the job's scratch,
        # never the checkout itself: a local-directory
        # install leaves build/ and egg-info artefacts in
        # its source tree, and this job's checks judge that
        # tree — they would be judging the install's litter,
        # not the change (the prove fallback's discipline,
        # issue #502, whose manifest the copy carries).
        script = "\n".join(
            [
                'src="$RUNNER_TEMP/gameright-checkout"',
                'mkdir -p "$src"',
                'cp -r packages "$src/"',
                'cp pyproject.toml README.md LICENSE "$src/"',
                '( cd "$src" && python3 -m pip install ./packages/gameright-*/ . )',
            ]
        )
        return [
            "      - name: Install gameright (this checkout)",
            *_run_lines(script),
        ]
    # The install is unpinned (issue #392): the latest
    # published gameright, whatever that is when the job runs.
    # The metapackage exact-pins its own closure, so "latest"
    # names one coherent release, never a mix of versions.
    return [
        "      - name: Install gameright (latest)",
        *_run_lines("python3 -m pip install gameright"),
    ]
