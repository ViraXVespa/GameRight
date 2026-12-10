"""``gameright setup ci``: generate the GitHub Actions workflow for a tree's checks.

Every gate GameRight ships is a headless CLI call with an exit code
and a RESULT line — CI-ready by construction. What adopters did not
have was the wiring: docs/adopting.md prescribed copying the pattern
of GameRight's own ``changelog-pr`` workflow by hand. This command
is that wiring, generated: it looks at the tree, finds the check
surfaces the tree actually carries, and writes
``.github/workflows/gameright.yml`` with one job per surface,
installing gameright pinned to the version doing the generating.

The surfaces, and how each is detected — each mirrors how the check
itself decides applicability, so a check that would only INFO-skip
on the tree never gets a job:

- **changelog** — the tree carries the changelog scheme:
  ``CHANGELOG.md``, or pending entries under
  ``changelog/unreleased/``. The job is the ``changelog-pr``
  pattern generalized: full-history checkout, the change set
  diffed against the PR base, ``doc changelog check`` over it.
- **roadmap** — ``design/roadmap.yaml`` exists (``doc roadmap
  check`` reports a missing source in plain words and checks
  nothing without one).
- **code-map** — ``design/code-map.md`` exists (``doc code-map
  check`` degrades to an INFO over a missing map).
- **contracts** — the tree declares its layout in
  ``design/routes.yaml`` (``prove contracts`` validates the
  registry those routes route through).
- **load-graph** — the same ``design/routes.yaml`` (``prove
  load-graph`` checks the routing graph itself: every doc the
  routes name exists, every design doc is routed). Wired beside
  contracts since the starter (issue #139) made the routing
  check a CI citizen: the demo's graph checker had no automated
  trigger at all, and its rot was invisible until someone
  remembered to run it (issue #141).
- **tasks** — ``design/tasks/`` exists (``doc task check``
  lints the task files' format; it fails over a missing folder,
  so the folder's presence is the surface).
- **file-cap** — the tree's effective code roots hold at least
  one file of a configured file type (``prove file-cap`` INFOs
  over an empty universe — issue #64's no-vacuous-PASS rule).
- **script-cap** — the tree carries at least one ``.gd`` file
  (``prove script-cap`` reports a tree with no scripts in plain
  words and checks nothing; wiring it there would be a vacuous
  green). Added with the dogfood pass (issue #283): the surface
  predates the generator, and a Godot tree's scripts are as much
  a CI citizen as its Python files.
- **deps** — the tree carries its own ``deps.toml`` at the root
  (``prove deps`` reads the manifest a tree carries).
- **prove** — the tree declares its prove ruleset in
  ``design/prove_rules.yaml`` (issue #283). The job is the
  changelog job's shape — pull-request only, full-history
  checkout — because the umbrella is diff-driven: it selects
  the checks the change set needs from the tree's own ruleset
  and runs them under one verdict. A tree without a ruleset
  gets no prove job: the umbrella's built-in default selection
  is a local convenience, not a declaration a tree has made
  about its CI. docs-size deliberately gets no job of its own:
  standalone it is the flat INFO sweep, which cannot fail, so
  a job for it would be a vacuous green — its tier judgement
  rides this surface, where the ruleset drives it.

A routes.yaml that is present but unreadable, or a code_roots /
file_types declaration the readers refuse, is a problem in plain
words and the command fails without writing: the jobs would stand
on that declaration, so a broken one is reported, never silently
defaulted past — the same rule the checks themselves keep.

Write discipline, in the house style: the generated file is plain
YAML, generated once and owned thereafter. An existing workflow
that differs from a fresh generation is a plain-words refusal
(nothing written) unless ``--force`` overwrites it deliberately;
an identical one is a PASS ("already set up"). ``--check`` is the
drift read: PASS while the installed file is what the current
tree and this gameright version would generate, FAIL in plain
words when it is stale or missing, and it never writes.

The YAML is emitted as text from the detected surfaces — core is
stdlib-only, and generation needs no YAML parser. Other CI systems
get no generator: docs/setup.md lists the raw commands the
workflow runs, so GitLab/Jenkins users wire the same checks by
hand.

``--auto-render`` generates a second, separate workflow beside
the checks (issue #127): the checks only *detect* stale generated
surfaces, so a tree's generated files (ROADMAP.md, the README
roadmap block, roadmap-badge.json) can still sit stale on the
default branch between a source-only merge and the next render —
and stale generated files are merge-conflict bait, including the
variant where a conflicting PR silently gets no CI runs at all.
``.github/workflows/gameright-autorender.yml`` is the prevention:
on every push to the default branch it runs this module as a
script (``python3 -m gameright.core.cisetup autorender``), which
re-renders the tree's generated surfaces and commits the result
back. It is a separate file on purpose: the checks workflow stays
read-only, and the one workflow that writes is small, carries
``contents: write`` alone, and can be deleted without touching
the checks. The commit-back decision — is the tree dirty after
rendering, and which files moved — lives in :func:`auto_render_run`
here, not in YAML shell, so the test suite pins it against fixture
git repos. Loop safety is structural twice over: pushes made with
the workflow's own token do not re-trigger workflows, and even
with a token that does re-trigger, the second run renders a fresh
tree, finds nothing to commit, and no-ops.

Step ordering inside the emitted jobs follows the CI direction
(2026-12-09, issue #259): steps that are not order-dependent run
shortest first, so cheap failures surface before long steps are
paid for; dependent steps keep their required order. Audited
against it, every job this module emits is a pure dependent
chain — checkout, setup-python, the pinned install, then the
job's single check, each step consuming what the steps before
it produced (the changelog job's one run step folds its diff
and its check together because the check consumes the diff) —
so no job carries two independent steps whose order could be
swapped, and the emitted order is the chain's order. The jobs
themselves run in parallel, so their order in the file carries
no timing. The test suite pins the property: it classifies
every emitted step, and a future step outside the chain — a
second check in one job, say — must be duration-classified
there and emitted shortest-first among the job's independent
steps, or the suite fails.

Every run step is emitted as a literal block scalar
(``run: |``), never a plain scalar (issue #272). A plain
scalar is read under YAML's comment rule — a ` #` in the text
starts a comment and silently truncates the value — so any
step text carrying an issue citation reaches the runner cut
in half. That failure was found in DepthDriver (their issue
#906): the steps that truncated there were DepthDriver's own
hand-added guard steps in their owned copy, not generator
output — but the generator's own run steps were plain scalars
too, modelling exactly the shape that broke, and one
citation-bearing step text away from the same truncation.
The block-scalar discipline removes the shape: whatever a
step's text contains, the command the runner receives is the
command the generator wrote. The test suite pins the
round-trip: it reads every emitted run value back under the
scalar rules and checks it against the intended command,
including a step whose text cites an issue.
"""
from __future__ import annotations

import argparse
import io
import sys
import tempfile
from pathlib import Path

from . import __version__, contract
from .found import Found, _git, _missing_root, _root, _walk, code_roots, file_types, read_routes

WORKFLOW_REL = ".github/workflows/gameright.yml"
AUTORENDER_WORKFLOW_REL = ".github/workflows/gameright-autorender.yml"

CHANGELOG_REL = "CHANGELOG.md"
UNRELEASED_REL = "changelog/unreleased"
ROADMAP_REL = "design/roadmap.yaml"
CODE_MAP_REL = "design/code-map.md"
ROUTES_REL = "design/routes.yaml"
TASKS_REL = "design/tasks"
DEPS_REL = "deps.toml"
PROVE_RULES_REL = "design/prove_rules.yaml"

# Surface keys in job order: the order jobs appear in the generated
# workflow and in this command's report lines.
SURFACE_ORDER = (
    "changelog", "roadmap", "code-map", "contracts", "load-graph",
    "tasks", "file-cap", "script-cap", "deps", "prove",
)

# What each surface's job is called, for the report lines.
SURFACE_TITLES = {
    "changelog": "changelog entry check (doc changelog check)",
    "roadmap": "roadmap check (doc roadmap check)",
    "code-map": "code-map check (doc code-map check)",
    "contracts": "CLI contracts check (prove contracts)",
    "load-graph": "routing check (prove load-graph)",
    "tasks": "task check (doc task check)",
    "file-cap": "file cap check (prove file-cap)",
    "script-cap": "script cap check (prove script-cap)",
    "deps": "dependency check (prove deps)",
    "prove": "diff-driven prove (prove prove)",
}

# The surfaces whose generated files an auto-render can keep fresh:
# surface key -> the render command, as CLI argv words. Only the
# roadmap renders adopter-facing files today (ROADMAP.md, the
# README block, roadmap-badge.json); a future render joins by
# adding its surface here, and generation + the runner follow.
RENDER_COMMANDS = {
    "roadmap": ("doc", "roadmap", "render"),
}

# The auto-render commit, in plain words, and the identity it is
# made under: the commit is the tool's, whoever's CI runs it.
COMMIT_MESSAGE = "Regenerate surfaces (gameright setup ci)"
COMMIT_NAME = "gameright setup ci"
COMMIT_EMAIL = "setup-ci@localhost"


def detect_surfaces(root: Path) -> tuple[list[str], list[str]]:
    """(surfaces, problems) for a tree: the check surfaces it carries.

    Surfaces come back in SURFACE_ORDER. A present-but-unreadable
    declaration (routes.yaml, code_roots, file_types) is a problem,
    not a missing surface: the checks stand on those declarations,
    so the generation stands on them too.
    """
    surfaces: set[str] = set()
    problems: list[str] = []

    if (root / CHANGELOG_REL).is_file() or (root / UNRELEASED_REL).is_dir():
        surfaces.add("changelog")
    if (root / ROADMAP_REL).is_file():
        surfaces.add("roadmap")
    if (root / CODE_MAP_REL).is_file():
        surfaces.add("code-map")
    if (root / TASKS_REL).is_dir():
        surfaces.add("tasks")
    if (root / DEPS_REL).is_file():
        surfaces.add("deps")

    routes_path = root / ROUTES_REL
    if routes_path.exists():
        _data, problem = read_routes(routes_path)
        if problem:
            problems.append(problem)
        else:
            surfaces.add("contracts")
            surfaces.add("load-graph")

    roots, roots_problem = code_roots(root)
    if roots_problem and roots_problem not in problems:
        problems.append(roots_problem)
    types, types_problem = file_types(root)
    if types_problem and types_problem not in problems:
        problems.append(types_problem)
    if not roots_problem and not types_problem:
        extensions = tuple(ext for entry in types for ext in entry.extensions)
        if _typed_file_count(root, roots, extensions):
            surfaces.add("file-cap")

    if any(
        name.endswith(".gd")
        for _dirpath, filenames in _walk(root)
        for name in filenames
    ):
        surfaces.add("script-cap")
    if (root / PROVE_RULES_REL).is_file():
        surfaces.add("prove")

    return [key for key in SURFACE_ORDER if key in surfaces], problems


def renderable_surfaces(surfaces: list[str]) -> list[str]:
    """The surfaces among ``surfaces`` an auto-render can re-render."""
    return [key for key in SURFACE_ORDER if key in surfaces and key in RENDER_COMMANDS]


def _typed_file_count(root: Path, roots: list[str], extensions: tuple[str, ...]) -> int:
    """Files of the configured types under the tree's code roots."""
    count = 0
    for rel in roots:
        base = root / rel
        if not base.is_dir():
            continue
        for dirpath, filenames in _walk(base):
            count += sum(1 for name in filenames if name.lower().endswith(extensions))
    return count


def _run_lines(command: str) -> list[str]:
    """A step's ``run`` lines: the command as a literal block scalar.

    Every run step this module emits takes this shape — never a
    plain scalar. A plain scalar is read under YAML's comment
    rule: a ` #` anywhere in the text starts a comment and the
    value is silently truncated there, so a step whose text cites
    an issue (`... GUARD_INPUTS, issue #894`) reaches the runner
    cut in half, its quote unterminated — DepthDriver issue #906,
    this repo's issue #272. A literal block scalar carries the
    text verbatim, so the command a step runs is the command the
    generator wrote, whatever the text contains. The changelog
    job's run step has always been a block scalar; this makes
    the discipline uniform across every emitted step.
    """
    return ["        run: |", *[f"          {line}" for line in command.splitlines()]]


def _install_step(version: str) -> list[str]:
    return [
        "      - name: Install gameright (pinned)",
        *_run_lines(f'python3 -m pip install "gameright=={version}"'),
    ]


def _plain_job(job: str, step_name: str, command: str, version: str) -> list[str]:
    return [
        f"  {job}:",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - uses: actions/checkout@v4",
        "      - uses: actions/setup-python@v5",
        "        with:",
        '          python-version: "3.12"',
        *_install_step(version),
        f"      - name: {step_name}",
        *_run_lines(command),
    ]


def _changelog_job(version: str) -> list[str]:
    # The changelog-pr pattern, generalized: the check needs the PR
    # base ref and the change set's name-status diff, so the checkout
    # is full-history and the job only runs on pull_request events
    # (a workflow_dispatch run has no base ref to diff against).
    return [
        "  changelog:",
        "    if: github.event_name == 'pull_request'",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - uses: actions/checkout@v4",
        "        with:",
        "          fetch-depth: 0",
        "      - uses: actions/setup-python@v5",
        "        with:",
        '          python-version: "3.12"',
        *_install_step(version),
        "      - name: Check the change set's changelog entry",
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref }}",
        *_run_lines(
            'git diff --name-status "$BASE_REF...HEAD" > "$RUNNER_TEMP/change.diff"\n'
            'gameright doc changelog check --root . --diff "$RUNNER_TEMP/change.diff" '
            '--base-ref "$BASE_REF"'
        ),
    ]


def _prove_job(version: str) -> list[str]:
    # The changelog job's shape, for the same reason: the umbrella
    # is diff-driven, so it needs the PR base ref and a full-history
    # checkout to read the range, and a workflow_dispatch run has
    # no base ref to diff against.
    return [
        "  prove:",
        "    if: github.event_name == 'pull_request'",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - uses: actions/checkout@v4",
        "        with:",
        "          fetch-depth: 0",
        "      - uses: actions/setup-python@v5",
        "        with:",
        '          python-version: "3.12"',
        *_install_step(version),
        "      - name: Prove the change set under the tree's ruleset",
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref }}",
        *_run_lines(
            'gameright prove prove --root . --range "$BASE_REF...HEAD"'
        ),
    ]


_JOB_BUILDERS = {
    "roadmap": lambda version: _plain_job(
        "roadmap", "Check the roadmap", "gameright doc roadmap check --root .", version
    ),
    "code-map": lambda version: _plain_job(
        "code-map", "Check the code map", "gameright doc code-map check --root .", version
    ),
    "contracts": lambda version: _plain_job(
        "contracts", "Check the CLI contracts", "gameright prove contracts", version
    ),
    "load-graph": lambda version: _plain_job(
        "load-graph", "Check the routing graph", "gameright prove load-graph --root .", version
    ),
    "tasks": lambda version: _plain_job(
        "tasks", "Check the task files", "gameright doc task check --root .", version
    ),
    "file-cap": lambda version: _plain_job(
        "file-cap", "Check the file caps", "gameright prove file-cap --root .", version
    ),
    "script-cap": lambda version: _plain_job(
        "script-cap", "Check the script caps", "gameright prove script-cap --root .", version
    ),
    "deps": lambda version: _plain_job(
        "deps", "Check the declared dependencies", "gameright prove deps", version
    ),
}


def render_workflow(surfaces: list[str], version: str) -> str:
    """The workflow text for a surface set, as `version` generates it."""
    lines = [
        f"# Generated by `gameright setup ci` (gameright {version}): the checks",
        "# this tree carries, wired for GitHub Actions. Generated once, owned",
        "# thereafter — edit freely. `gameright setup ci --check` reports how",
        "# far this file has drifted from a fresh generation; `gameright",
        "# setup ci --force` regenerates it.",
        "name: GameRight checks",
        "",
        "on:",
        "  pull_request:",
        "  workflow_dispatch:",
        "",
        "permissions:",
        "  contents: read",
        "",
        "jobs:",
    ]
    for key in SURFACE_ORDER:
        if key not in surfaces:
            continue
        if key == "changelog":
            lines += _changelog_job(version)
        elif key == "prove":
            lines += _prove_job(version)
        else:
            lines += _JOB_BUILDERS[key](version)
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


def render_autorender_workflow(version: str) -> str:
    """The auto-render workflow text, as `version` generates it.

    The text is the same for every tree: which renders run is a
    runtime decision (:func:`auto_render_run` detects the tree's
    surfaces when it runs), so the file only fixes the trigger,
    the pin, and the runner invocation.
    """
    lines = [
        f"# Generated by `gameright setup ci --auto-render` (gameright {version}):",
        "# keep this tree's generated surfaces fresh on the default branch.",
        "#",
        "# On every push to the default branch this workflow re-renders the",
        "# tree's generated surfaces (today: the roadmap's ROADMAP.md, README",
        "# block and roadmap-badge.json) and, if rendering changed anything,",
        "# commits the regenerated files back and pushes. A push that changes",
        "# no source changes nothing: the run renders, finds the tree clean,",
        "# and no-ops — which is also what stops the workflow's own push from",
        "# looping (a re-run finds nothing to commit). This is the one",
        "# generated workflow that writes; the checks workflow stays",
        "# read-only. To stop the auto-render, delete this file — nothing",
        "# else depends on it. `gameright setup ci --check` reports this",
        "# file's drift from a fresh generation, like the checks workflow.",
        "name: GameRight auto-render",
        "",
        "on:",
        "  push:",
        "  workflow_dispatch:",
        "",
        "permissions:",
        "  contents: write",
        "",
        "# Serialize runs: two pushes in quick succession queue instead of",
        "# racing to push the same branch.",
        "concurrency:",
        "  group: gameright-autorender",
        "  cancel-in-progress: false",
        "",
        "jobs:",
        "  autorender:",
        "    if: github.event_name == 'workflow_dispatch' || github.ref_name == github.event.repository.default_branch",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - uses: actions/checkout@v4",
        "      - uses: actions/setup-python@v5",
        "        with:",
        '          python-version: "3.12"',
        *_install_step(version),
        "      - name: Re-render the generated surfaces and commit any changes back",
        "        env:",
        "          BRANCH: ${{ github.ref_name }}",
        *_run_lines(
            'python3 -m gameright.core.cisetup autorender --root . --branch "$BRANCH"'
        ),
    ]
    return "\n".join(lines) + "\n"


def _read_existing(target: Path) -> str | None:
    """The file's text, "" when unreadable, None when absent."""
    if not target.is_file():
        return None
    try:
        return target.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return ""  # unreadable counts as differing, never as matching


def build_ci(
    root: Path, *, check: bool = False, force: bool = False, auto_render: bool = False
) -> Found:
    """Generate (or, with ``check``, drift-read) a tree's CI workflow.

    With ``auto_render``, the auto-render workflow is generated
    beside the checks workflow when the tree carries a surface
    with a render, and the pair is written — or refused — as one:
    a differing file blocks both writes unless ``force``. Without
    the flag the auto-render file is never written and never
    blocks; in ``check`` mode an installed one is still read for
    drift, because its presence is the tree's opt-in.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to set up CI for")
    surfaces, problems = detect_surfaces(root)
    if problems:
        lines = [
            "The tree's check surfaces could not be read, so no workflow "
            "was generated from them:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append(
            "Fix the declaration named above, then run "
            "`gameright setup ci` again. Nothing was written."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "surfaces-unreadable", "surfaces": 0},
        )
    if not surfaces:
        lines = [
            f"No GameRight check surfaces found under {root}: no "
            f"{CHANGELOG_REL} or {UNRELEASED_REL}/ (the changelog scheme), "
            f"no {ROADMAP_REL}, no {CODE_MAP_REL}, no {ROUTES_REL}, no "
            f"{TASKS_REL}/, no {DEPS_REL}, no {PROVE_RULES_REL}, no .gd "
            "files, and no code files under the tree's code roots.",
            "There is nothing to wire into CI yet. Adopt a surface first "
            "(docs/adopting.md walks through them), then run "
            "`gameright setup ci` again. Nothing was written.",
        ]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "no-surfaces", "surfaces": 0},
        )

    renderable = renderable_surfaces(surfaces)
    fields = {
        "workflow": WORKFLOW_REL,
        "autorender_workflow": AUTORENDER_WORKFLOW_REL,
        "surfaces": ",".join(surfaces),
        "jobs": len(surfaces),
        "version": __version__,
        "changed": 0,
    }

    # (rel, fresh text, existing text) for each file this run manages.
    managed: list[tuple[str, str, str | None]] = [
        (WORKFLOW_REL, render_workflow(surfaces, __version__), _read_existing(root / WORKFLOW_REL))
    ]
    if auto_render and renderable:
        managed.append(
            (
                AUTORENDER_WORKFLOW_REL,
                render_autorender_workflow(__version__),
                _read_existing(root / AUTORENDER_WORKFLOW_REL),
            )
        )

    if check:
        return _check_ci(root, managed, auto_render, renderable, fields)

    differing = [rel for rel, text, existing in managed if existing is not None and existing != text]
    if differing and not force:
        lines = [
            f"{rel} already exists and differs from what this tree "
            "would generate, so it was left exactly as it is."
            for rel in differing
        ]
        lines.append(
            "If it is hand-maintained, keep it — nothing needs "
            "to change. To replace it with a fresh generation, "
            "run `gameright setup ci --force`. Nothing was written."
        )
        error = "workflow-differs" if differing[0] == WORKFLOW_REL else "autorender-differs"
        return Found(lines=lines, status="FAIL", fields={**fields, "error": error})
    if all(existing == text for _rel, text, existing in managed):
        lines = [
            f"{WORKFLOW_REL} is already the workflow this tree "
            f"and gameright {__version__} generate — already set up."
        ]
        if len(managed) > 1:
            lines.append(
                f"{AUTORENDER_WORKFLOW_REL} is likewise current — "
                "the auto-render is set up too."
            )
        return Found(lines=lines, status="PASS", fields=fields)

    written: list[tuple[str, bool]] = []  # (rel, overwrote an existing file)
    for rel, text, existing in managed:
        if existing == text:
            continue
        try:
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
        except OSError as exc:
            return Found(
                lines=[
                    f"The workflow could not be written to {root / rel}: "
                    f"{exc.strerror or exc}. The generation stopped "
                    "partway; re-run to complete it."
                ],
                status="FAIL",
                fields={**fields, "error": "write-failed", "changed": len(written)},
            )
        written.append((rel, existing is not None))

    lines = []
    for rel, overwrote in written:
        verb = "Regenerated" if overwrote else "Wrote"
        if rel == WORKFLOW_REL:
            lines.append(
                f"{verb} {WORKFLOW_REL}: one job per check surface this tree carries "
                f"(gameright pinned to {__version__}):"
            )
            lines += [f"  {key}: {SURFACE_TITLES[key]}" for key in surfaces]
        else:
            lines.append(
                f"{verb} {AUTORENDER_WORKFLOW_REL}: on every push to the "
                "default branch it re-renders the tree's generated "
                "surfaces and commits any changes back, so they never "
                "sit stale on the default branch:"
            )
            lines += [
                f"  {key}: {' '.join(RENDER_COMMANDS[key])}" for key in renderable
            ]
        if overwrote:
            lines.append("The previous file was overwritten (--force).")
    if auto_render and not renderable:
        lines.append(
            "Auto-render: this tree carries no surface with a render "
            "to keep fresh (the roadmap render is the one today), so "
            f"no {AUTORENDER_WORKFLOW_REL} was generated."
        )
    lines.append(
        "The files are yours from here: edit them freely, and run "
        "`gameright setup ci --check` any time to see the drift "
        "from a fresh generation."
    )
    return Found(
        lines=lines, status="PASS", fields={**fields, "changed": len(written)}
    )


def _check_ci(
    root: Path,
    managed: list[tuple[str, str, str | None]],
    auto_render: bool,
    renderable: list[str],
    fields: dict,
) -> Found:
    """The drift read for ``build_ci``: every managed file, reported."""
    checks = list(managed)
    if len(checks) == 1:
        # The auto-render file is not a managed expectation on
        # this run (no flag, or a flag on a tree with nothing to
        # render): an installed one still joins the read — its
        # presence is the tree's opt-in — but a missing one is
        # simply not part of this tree's setup.
        existing = _read_existing(root / AUTORENDER_WORKFLOW_REL)
        if existing is not None:
            if renderable:
                checks.append(
                    (AUTORENDER_WORKFLOW_REL, render_autorender_workflow(__version__), existing)
                )
            else:
                checks.append((AUTORENDER_WORKFLOW_REL, "", existing))

    lines: list[str] = []
    error: str | None = None
    for rel, text, existing in checks:
        if existing is None:
            lines.append(f"No workflow at {rel} under {root}.")
            lines.append(
                "Run `gameright setup ci"
                + (" --auto-render" if rel == AUTORENDER_WORKFLOW_REL else "")
                + "` (without --check) to generate it. Nothing was written."
            )
            error = error or (
                "workflow-missing" if rel == WORKFLOW_REL else "autorender-missing"
            )
        elif text == "" and existing is not None:
            lines.append(
                f"{rel} is installed, but this tree no longer carries "
                "a surface with a render for it to keep fresh, so a "
                "fresh generation would not produce it."
            )
            lines.append(
                "Delete the file, or restore the surface it served. "
                "Nothing was written."
            )
            error = error or "autorender-stale"
        elif existing == text:
            lines.append(
                f"{rel} is what this tree and gameright "
                f"{__version__} would generate — no drift."
            )
        else:
            lines.append(
                f"{rel} differs from what this tree and "
                f"gameright {__version__} would generate: the tree's "
                "check surfaces or the generating version have moved "
                "since it was written, or it was edited by hand."
            )
            lines.append(
                "Hand edits are yours to keep — the file is owned "
                "once generated. To regenerate instead, run "
                "`gameright setup ci --force`. Nothing was written."
            )
            error = error or (
                "workflow-stale" if rel == WORKFLOW_REL else "autorender-stale"
            )
    if auto_render and not renderable:
        lines.append(
            "Auto-render: this tree carries no surface with a render "
            "to keep fresh, so no auto-render workflow is expected."
        )
    if error:
        return Found(lines=lines, status="FAIL", fields={**fields, "error": error})
    return Found(lines=lines, status="PASS", fields=fields)


# ---------------------------------------------------------------------------
# the auto-render runner: what the generated workflow invokes
# ---------------------------------------------------------------------------


def _changed_paths(root: Path) -> list[str] | None:
    """Paths git reports changed (staged, unstaged, untracked).

    None when git cannot say. Rename/copy entries contribute both
    their paths.
    """
    code, out, _err = _git(root, "status", "--porcelain=v1", "-z")
    if code != 0:
        return None
    tokens = out.split("\0")
    paths: list[str] = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if len(token) < 4:
            continue
        status, path = token[:2], token[3:]
        paths.append(path)
        if "R" in status or "C" in status:
            if i < len(tokens) and tokens[i]:
                paths.append(tokens[i])
            i += 1
    return paths


def auto_render_run(root: Path, *, branch: str | None = None) -> Found:
    """Re-render a tree's generated surfaces; commit and push any change.

    This is the whole of the auto-render workflow's behaviour, kept
    here — not in YAML shell — so it is testable: the generated
    workflow only installs the pinned gameright and invokes this
    through ``python3 -m gameright.core.cisetup autorender``.

    The run refuses, in plain words and before changing anything,
    when the tree is not a git working tree with an ``origin`` to
    push to, when no target branch can be named, or when the tree
    already carries uncommitted changes — the commit it makes must
    hold regenerated files and nothing else. After rendering, a
    clean tree is a PASS no-op (that is the loop guard: the push
    this run makes re-triggers the workflow, whose run then finds
    nothing to do); a dirty tree is staged wholesale — the
    pre-render cleanliness check is what makes "wholesale" mean
    exactly "what the renders produced" — committed under the
    tool's identity, and pushed to ``branch``.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to auto-render")
    code, out, _err = _git(root, "rev-parse", "--is-inside-work-tree")
    if code != 0 or out.strip() != "true":
        return Found(
            lines=[
                f"{root} is not a git working tree, so there is no "
                "branch for an auto-render to commit back to. "
                "Nothing was rendered or committed."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    code, _out, _err = _git(root, "remote", "get-url", "origin")
    if code != 0:
        return Found(
            lines=[
                "This tree's git has no `origin` remote, so a "
                "regenerated surface would have nowhere to push. "
                "Add the remote, then run the auto-render again. "
                "Nothing was rendered or committed."
            ],
            status="FAIL",
            fields={"error": "no-origin"},
        )
    if branch is None:
        code, out, _err = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
        branch = out.strip() if code == 0 else ""
        if not branch or branch == "HEAD":
            return Found(
                lines=[
                    "No branch was named and the checkout is not on "
                    "one (detached HEAD), so the auto-render cannot "
                    "tell where its commit belongs. Pass --branch. "
                    "Nothing was rendered or committed."
                ],
                status="FAIL",
                fields={"error": "no-branch"},
            )

    surfaces, problems = detect_surfaces(root)
    if problems:
        lines = [
            "The tree's check surfaces could not be read, so "
            "nothing was rendered:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append("Nothing was rendered or committed.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "surfaces-unreadable", "branch": branch},
        )
    renderable = renderable_surfaces(surfaces)
    if not renderable:
        return Found(
            lines=[
                "This tree carries no surface with a render to keep "
                "fresh (the roadmap render is the one today), so "
                "the auto-render has nothing to do here. Nothing "
                "was rendered or committed."
            ],
            status="FAIL",
            fields={"error": "nothing-to-render", "branch": branch},
        )

    before = _changed_paths(root)
    if before is None:
        return Found(
            lines=[
                "git could not report this tree's state, so the "
                "auto-render cannot promise its commit would hold "
                "only regenerated files. Nothing was rendered or "
                "committed."
            ],
            status="FAIL",
            fields={"error": "git-status-failed", "branch": branch},
        )
    if before:
        lines = [
            "The tree already has uncommitted changes, and an "
            "auto-render commit must hold regenerated files and "
            "nothing else, so nothing was rendered:"
        ]
        lines += [f"  changed: {path}" for path in before]
        lines.append("Commit or stash them first, then run the auto-render again.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "tree-dirty", "branch": branch},
        )

    # The renders dispatch through the CLI itself — the same code
    # path `gameright doc roadmap render` takes — so what CI runs
    # is what a user runs. Imported here: the CLI is resolved when
    # the run happens, never at this module's import time.
    from . import cli

    rendered: list[str] = []
    for key in renderable:
        argv = [*RENDER_COMMANDS[key], "--root", str(root)]
        buffer = io.StringIO()
        with tempfile.TemporaryDirectory(prefix="gameright-autorender-") as logs:
            try:
                code = cli.main(argv, stream=buffer, log_root=Path(logs))
            except SystemExit:
                code = 2
        if code != 0:
            tail = [line for line in buffer.getvalue().splitlines() if line.strip()]
            lines = [
                f"`gameright {' '.join(RENDER_COMMANDS[key])}` did not "
                "succeed, so nothing was committed. Its output ended:"
            ]
            lines += [f"  {line}" for line in tail[-5:]]
            return Found(
                lines=lines,
                status="FAIL",
                fields={"error": "render-failed", "branch": branch, "surface": key},
            )
        rendered.append(key)

    changed = _changed_paths(root)
    if changed is None:
        return Found(
            lines=[
                "git could not report this tree's state after "
                "rendering, so nothing was committed — the rendered "
                "files are in the working tree, uncommitted."
            ],
            status="FAIL",
            fields={"error": "git-status-failed", "branch": branch},
        )
    render_words = ", ".join(
        f"`gameright {' '.join(RENDER_COMMANDS[key])}`" for key in rendered
    )
    if not changed:
        return Found(
            lines=[
                f"Ran {render_words}: every generated surface was "
                "already fresh, so there is nothing to commit."
            ],
            status="PASS",
            fields={"branch": branch, "renders": ",".join(rendered), "committed": 0},
        )

    code, _out, err = _git(root, "add", "-A")
    if code == 0:
        code, _out, err = _git(
            root,
            "-c",
            f"user.name={COMMIT_NAME}",
            "-c",
            f"user.email={COMMIT_EMAIL}",
            "commit",
            "-m",
            COMMIT_MESSAGE,
        )
    if code != 0:
        lines = [
            "Rendering changed files, but the commit did not "
            "succeed, so nothing was pushed. The rendered files "
            "are in the working tree."
        ]
        lines += [f"  git: {line}" for line in err.splitlines() if line.strip()]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "commit-failed", "branch": branch},
        )
    code, _out, err = _git(root, "push", "origin", f"HEAD:refs/heads/{branch}")
    if code != 0:
        lines = [
            f"The regenerated files were committed locally as "
            f"\"{COMMIT_MESSAGE}\", but the push to {branch} did "
            "not succeed:"
        ]
        lines += [f"  git: {line}" for line in err.splitlines() if line.strip()]
        lines.append("Push the commit, or fix the cause and re-run.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "push-failed", "branch": branch, "committed": 1},
        )
    lines = [
        f"Ran {render_words} and committed the regenerated "
        f"files back to {branch} (\"{COMMIT_MESSAGE}\"):"
    ]
    lines += [f"  regenerated: {path}" for path in changed]
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "branch": branch,
            "renders": ",".join(rendered),
            "committed": 1,
            "files": ",".join(changed),
        },
    )


def ci(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup ci``."""
    found = build_ci(
        _root(ctx),
        check=bool(getattr(ctx.args, "check", False)),
        force=bool(getattr(ctx.args, "force", False)),
        auto_render=bool(getattr(ctx.args, "auto_render", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


def main(argv: list[str] | None = None) -> int:
    """``python3 -m gameright.core.cisetup``: the module as a script.

    One subcommand — the auto-render workflow's step. The workflow
    YAML the command generates installs the pinned gameright and
    invokes this, so everything the workflow does beyond plumbing
    is :func:`auto_render_run`, under the usual RESULT contract.
    """
    parser = argparse.ArgumentParser(
        prog="gameright.core.cisetup",
        description="The scripted half of `gameright setup ci`.",
    )
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser(
        "autorender",
        help="Re-render the tree's generated surfaces and commit "
        "any changes back (the auto-render workflow's step).",
    )
    run.add_argument("--root", default=".", help="Tree to re-render (default: this directory).")
    run.add_argument(
        "--branch",
        default=None,
        help="Branch to push the commit to (default: the checked-out branch).",
    )
    args = parser.parse_args(argv)

    def body(out: contract.Reporter) -> tuple[str, dict]:
        found = auto_render_run(Path(args.root), branch=args.branch)
        for line in found.lines:
            out.line(line)
        return found.status, dict(found.fields)

    return contract.run(body)


if __name__ == "__main__":
    sys.exit(main())
