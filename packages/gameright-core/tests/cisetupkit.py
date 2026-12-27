import io
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import __version__, cli






FULL_TREE_FILES = {
    "CHANGELOG.md": "# Changelog\n\n## 0.1.0 — 2026-01-01\n\n- Start.\n",
    # A valid minimal manifest (issue #907): generation now
    # reads the tree's deps aggregate for the affected-tests
    # job's provisioning, under the deps system's own
    # validation — the stub must be a manifest, not a marker.
    "deps.toml": (
        '[git]\nkind = "program"\nrequired = true\n'
        'find = ["git"]\nneeded_by = "everything"\n'
        'get = "Install git."\n'
    ),
    "design/roadmap.yaml": "milestones: []\n",
    "design/code-map.md": "# Code map\n",
    "design/routes.yaml": (
        "code_roots: [scripts]\n"
        "doors:\n"
        "  overview:\n"
        "    file: design/overview.md\n"
        "    jobs: {}\n"
    ),
    "design/prove_rules.yaml": "checks: {}\n",
    "scripts/tool.py": "print('hi')\n",
    "scripts/game.gd": "extends Node\n",
}


ALL_SURFACES = [
    "changelog", "roadmap", "code-map", "contracts", "load-graph",
    "file-cap", "script-cap", "deps", "prove",
]


def make_tree(files: dict[str, str]) -> tempfile.TemporaryDirectory:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp


def job_names(workflow: str) -> list[str]:
    """Job keys in a generated workflow: two-space keys under `jobs:`."""
    lines = workflow.splitlines()
    start = lines.index("jobs:")
    names = []
    for line in lines[start + 1 :]:
        if line and not line.startswith(" "):
            break
        if line.startswith("  ") and not line.startswith("   ") and line.rstrip().endswith(":"):
            names.append(line.strip()[:-1])
    return names


def run_values(workflow: str) -> list[str]:
    """Every step's `run` value in a generated workflow, in order.

    A small reader for the scalar shapes a workflow can carry —
    not a general YAML parser (the suite is stdlib-only). It
    models the two YAML rules that decide a run step's value: a
    literal block scalar (`run: |`) reads verbatim, and a plain
    scalar reads under the comment rule — the first ` #` starts
    a comment and the value ends there, the silent truncation
    DepthDriver's issue #906 hit.
    """
    values: list[str] = []
    lines = workflow.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip(" ")
        if not stripped.startswith("run: "):
            i += 1
            continue
        indent = len(line) - len(stripped)
        rest = stripped[len("run: ") :]
        if rest != "|":
            cut = rest.find(" #")
            if cut != -1:
                rest = rest[:cut]
            values.append(rest.rstrip())
            i += 1
            continue
        block: list[str] = []
        i += 1
        while i < len(lines):
            inner = lines[i]
            inner_indent = len(inner) - len(inner.lstrip(" "))
            if inner.strip() and inner_indent <= indent:
                break
            block.append(inner[indent + 2 :] if inner.strip() else "")
            i += 1
        while block and not block[-1]:
            block.pop()
        values.append("\n".join(block) + "\n" if block else "")
    return values


# The resolved-version report step's script (issue #392), as
# the generator emits it after every install: provenance
# replaces the pin, so each job names the version it resolved
# before its check runs.
VERSION_SCRIPT = '''resolved="$(python3 -m pip show gameright | grep '^Version:' | cut -d ' ' -f 2)"
if [ -z "$resolved" ]; then
  echo "The installed gameright version could not be named, so this run proves against nothing it can cite." >&2
  exit 1
fi
echo "gameright $resolved — the latest published release, resolved at run time"
{
  echo "## gameright $resolved"
  echo "This job installed the latest published gameright at run time and proves against $resolved (issue #392: provenance replaces the pin)."
} >> "$GITHUB_STEP_SUMMARY"'''


# The base-ref fetch step's script (issue #337), as the
# generator emits it for the changelog job; the prove job's
# is the same minus the v* tag fetch line.
FETCH_SCRIPT = """base="origin/$BASE_BRANCH"
spec="+refs/heads/$BASE_BRANCH:refs/remotes/origin/$BASE_BRANCH"
git fetch --no-tags --depth=32 origin "$spec"
git fetch --no-tags --depth=1 origin "+refs/tags/v*:refs/tags/v*"
depth=32
prev=""
while true; do
  mb="$(git merge-base "$base" HEAD || true)"
  if [ -n "$mb" ] && [ "$mb" = "$prev" ]; then
    break
  fi
  if [ -z "$mb" ] && [ "$(git rev-parse --is-shallow-repository)" != "true" ]; then
    echo "No merge base between $base and HEAD even with full history." >&2
    exit 1
  fi
  prev="$mb"
  if [ "$(git rev-parse --is-shallow-repository)" = "true" ]; then
    if [ "$depth" -gt 4096 ]; then
      git fetch --no-tags --unshallow origin "$spec"
      git fetch --no-tags --unshallow origin "+$HEAD_REF:refs/remotes/origin/pr-head"
    else
      depth=$((depth * 2))
      git fetch --no-tags --deepen=$depth origin "$spec"
      git fetch --no-tags --deepen=$depth origin "+$HEAD_REF:refs/remotes/origin/pr-head"
    fi
  fi
done
echo "merge-base $base...HEAD = $prev\""""


def carry_script(job: str, subcommand: str) -> str:
    """The carry probe's script (issue #902), as the generator
    emits it for a published-form prove-subcommand job: the
    pin's own copy — drift between this text and ciworkflow's
    fails the round-trip below."""
    return "\n".join(
        [
            f"if gameright prove {subcommand} --help >/dev/null 2>&1; then",
            '  echo "carried=true" >> "$GITHUB_OUTPUT"',
            f'  echo "The installed build ($(gameright --version)) carries prove {subcommand}: the check runs below."',
            "else",
            '  echo "carried=false" >> "$GITHUB_OUTPUT"',
            f'  echo "::warning::{job} stands down: the installed build ($(gameright --version)) does not carry prove {subcommand} yet (issue #902) — the check does not run on this change."',
            "  {",
            f'    echo "## {job}: standing down"',
            f'    echo "The build this job installed at run time — $(gameright --version), the latest published release, named in the version report above — does not carry \\`prove {subcommand}\\` yet: the command stands in the tree, ahead of the release that carries it, so the check cannot run and does not pretend to. The job activates itself, with no further change, on the first run whose installed release carries the command (issue #902)."',
            '  } >> "$GITHUB_STEP_SUMMARY"',
            "fi",
        ]
    )


def run_cli(argv, log_root):
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=Path(log_root))
    return code, stream.getvalue().splitlines()
