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
- **file-cap** — the tree's effective code roots hold at least
  one file of a configured file type (``prove file-cap`` INFOs
  over an empty universe — issue #64's no-vacuous-PASS rule).
- **deps** — the tree carries its own ``deps.toml`` at the root
  (``prove deps`` reads the manifest a tree carries).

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
"""
from __future__ import annotations

from pathlib import Path

from . import __version__
from .found import Found, _missing_root, _root, _walk, code_roots, file_types, read_routes

WORKFLOW_REL = ".github/workflows/gameright.yml"

CHANGELOG_REL = "CHANGELOG.md"
UNRELEASED_REL = "changelog/unreleased"
ROADMAP_REL = "design/roadmap.yaml"
CODE_MAP_REL = "design/code-map.md"
ROUTES_REL = "design/routes.yaml"
DEPS_REL = "deps.toml"

# Surface keys in job order: the order jobs appear in the generated
# workflow and in this command's report lines.
SURFACE_ORDER = ("changelog", "roadmap", "code-map", "contracts", "file-cap", "deps")

# What each surface's job is called, for the report lines.
SURFACE_TITLES = {
    "changelog": "changelog entry check (doc changelog check)",
    "roadmap": "roadmap check (doc roadmap check)",
    "code-map": "code-map check (doc code-map check)",
    "contracts": "CLI contracts check (prove contracts)",
    "file-cap": "file cap check (prove file-cap)",
    "deps": "dependency check (prove deps)",
}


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
    if (root / DEPS_REL).is_file():
        surfaces.add("deps")

    routes_path = root / ROUTES_REL
    if routes_path.exists():
        _data, problem = read_routes(routes_path)
        if problem:
            problems.append(problem)
        else:
            surfaces.add("contracts")

    roots, roots_problem = code_roots(root)
    if roots_problem and roots_problem not in problems:
        problems.append(roots_problem)
    types, types_problem = file_types(root)
    if types_problem and types_problem not in problems:
        problems.append(types_problem)
    if not roots_problem and not types_problem:
        extensions = tuple(ext for _name, exts, _limit in types for ext in exts)
        if _typed_file_count(root, roots, extensions):
            surfaces.add("file-cap")

    return [key for key in SURFACE_ORDER if key in surfaces], problems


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


def _install_step(version: str) -> list[str]:
    return [
        "      - name: Install gameright (pinned)",
        f'        run: python3 -m pip install "gameright=={version}"',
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
        f"        run: {command}",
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
        "        run: |",
        '          git diff --name-status "$BASE_REF...HEAD" > "$RUNNER_TEMP/change.diff"',
        '          gameright doc changelog check --root . --diff "$RUNNER_TEMP/change.diff" --base-ref "$BASE_REF"',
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
    "file-cap": lambda version: _plain_job(
        "file-cap", "Check the file caps", "gameright prove file-cap --root .", version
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
        else:
            lines += _JOB_BUILDERS[key](version)
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


def build_ci(root: Path, *, check: bool = False, force: bool = False) -> Found:
    """Generate (or, with ``check``, drift-read) a tree's CI workflow."""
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
            f"{DEPS_REL}, and no code files under the tree's code roots.",
            "There is nothing to wire into CI yet. Adopt a surface first "
            "(docs/adopting.md walks through them), then run "
            "`gameright setup ci` again. Nothing was written.",
        ]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "no-surfaces", "surfaces": 0},
        )

    text = render_workflow(surfaces, __version__)
    target = root / WORKFLOW_REL
    fields = {
        "workflow": WORKFLOW_REL,
        "surfaces": ",".join(surfaces),
        "jobs": len(surfaces),
        "version": __version__,
        "changed": 0,
    }
    existing: str | None = None
    if target.is_file():
        try:
            existing = target.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            existing = ""  # unreadable counts as differing, never as matching

    if check:
        if existing is None:
            return Found(
                lines=[
                    f"No workflow at {WORKFLOW_REL} under {root}.",
                    "Run `gameright setup ci` (without --check) to "
                    "generate it. Nothing was written.",
                ],
                status="FAIL",
                fields={**fields, "error": "workflow-missing"},
            )
        if existing == text:
            return Found(
                lines=[
                    f"{WORKFLOW_REL} is what this tree and gameright "
                    f"{__version__} would generate — no drift."
                ],
                status="PASS",
                fields=fields,
            )
        return Found(
            lines=[
                f"{WORKFLOW_REL} differs from what this tree and "
                f"gameright {__version__} would generate: the tree's "
                "check surfaces or the generating version have moved "
                "since it was written, or it was edited by hand.",
                "Hand edits are yours to keep — the file is owned "
                "once generated. To regenerate instead, run "
                "`gameright setup ci --force`. Nothing was written.",
            ],
            status="FAIL",
            fields={**fields, "error": "workflow-stale"},
        )

    if existing is not None and existing == text:
        return Found(
            lines=[
                f"{WORKFLOW_REL} is already the workflow this tree "
                f"and gameright {__version__} generate — already set up."
            ],
            status="PASS",
            fields=fields,
        )
    if existing is not None and not force:
        return Found(
            lines=[
                f"{WORKFLOW_REL} already exists and differs from "
                "what this tree would generate, so it was left "
                "exactly as it is.",
                "If it is hand-maintained, keep it — nothing needs "
                "to change. To replace it with a fresh generation, "
                "run `gameright setup ci --force`. Nothing was written.",
            ],
            status="FAIL",
            fields={**fields, "error": "workflow-differs"},
        )

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))
    except OSError as exc:
        return Found(
            lines=[
                f"The workflow could not be written to {target}: "
                f"{exc.strerror or exc}. Nothing was written."
            ],
            status="FAIL",
            fields={**fields, "error": "write-failed"},
        )
    verb = "Regenerated" if existing is not None else "Wrote"
    lines = [
        f"{verb} {WORKFLOW_REL}: one job per check surface this tree carries "
        f"(gameright pinned to {__version__}):"
    ]
    lines += [f"  {key}: {SURFACE_TITLES[key]}" for key in surfaces]
    if existing is not None:
        lines.append("The previous file was overwritten (--force).")
    lines.append(
        "The file is yours from here: edit it freely, and run "
        "`gameright setup ci --check` any time to see the drift "
        "from a fresh generation."
    )
    return Found(lines=lines, status="PASS", fields={**fields, "changed": 1})


def ci(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup ci``."""
    found = build_ci(
        _root(ctx),
        check=bool(getattr(ctx.args, "check", False)),
        force=bool(getattr(ctx.args, "force", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
