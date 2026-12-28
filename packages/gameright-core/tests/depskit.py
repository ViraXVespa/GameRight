import ast
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







ROOT = Path(__file__).resolve().parents[3]


# The per-toolset layout (issue #96): each toolset's source roots and
# the fragment folder of the manifest set that must declare what
# those sources invoke (issue #2388: one file per dep under the
# folder) — or None for a toolset that invokes nothing external
# itself (look rides core's shared git helper; img's module deps
# are its pyproject's, by the standing boundary) and therefore
# bundles no manifest.
# Prove bundles one since issue #472: its baselines module runs git
# itself for the --baseline-base judgement (its runner executing
# other programs' own argv is core's helper work, not an invocation
# of prove's own).
TOOLSETS = (
    (
        "gameright-core",
        (ROOT / "packages" / "gameright-core" / "src" / "gameright" / "core",),
        ROOT / "deps",
    ),
    (
        "gameright-media",
        (ROOT / "packages" / "gameright-media" / "src" / "gameright" / "media",),
        ROOT / "packages" / "gameright-media" / "src" / "gameright" / "media" / "data" / "deps",
    ),
    (
        "gameright-godot",
        (
            ROOT / "packages" / "gameright-godot" / "src" / "gameright" / "godot",
            ROOT / "packages" / "gameright-godot" / "src" / "godot_qa",
        ),
        ROOT / "packages" / "gameright-godot" / "src" / "gameright" / "godot" / "data" / "deps",
    ),
    (
        "gameright-godot-shot",
        (ROOT / "packages" / "gameright-godot-shot" / "src" / "gameright" / "godot_shot",),
        ROOT / "packages" / "gameright-godot-shot" / "src" / "gameright" / "godot_shot" / "data" / "deps",
    ),
    (
        "gameright-look",
        (ROOT / "packages" / "gameright-look" / "src" / "gameright" / "look",),
        None,
    ),
    (
        "gameright-doc",
        (ROOT / "packages" / "gameright-doc" / "src" / "gameright" / "doc",),
        ROOT / "packages" / "gameright-doc" / "src" / "gameright" / "doc" / "data" / "deps",
    ),
    (
        "gameright-prove",
        (ROOT / "packages" / "gameright-prove" / "src" / "gameright" / "prove",),
        ROOT / "packages" / "gameright-prove" / "src" / "gameright" / "prove" / "data" / "deps",
    ),
    (
        "gameright-img",
        (
            ROOT / "packages" / "gameright-img" / "src" / "gameright" / "img",
            ROOT / "packages" / "gameright-img" / "src" / "imglib",
        ),
        None,
    ),
    (
        "gameright-signal",
        (ROOT / "packages" / "gameright-signal" / "src" / "gameright" / "signal",),
        ROOT / "packages" / "gameright-signal" / "src" / "gameright" / "signal" / "data" / "deps",
    ),
)


def toolset_sources():
    """(owner, fragment paths) per toolset bundling a manifest,
    in TOOLSETS order — the checkout's sets as load sources."""
    return [
        (owner, tuple(sorted(folder.glob("*.toml"))))
        for owner, _roots, folder in TOOLSETS
        if folder
    ]


def toolsets_stand() -> bool:
    """Whether every toolset's fragment folder stands beside the
    tests (false in a single-package context)."""
    return all(
        folder.is_dir() for _owner, _roots, folder in TOOLSETS if folder
    )


MANIFEST = """
[git]
kind = "program"
required = true
find = ["git"]
version_args = ["--version"]
needed_by = "tests"
get = "Install git."

[godot]
kind = "program"
required = true
find = ["godot"]
env = "GODOT_BIN"
home_glob = ".local/share/godot/Godot_v*-stable_linux.x86_64"
version_args = ["--version"]
needed_by = "tests"
get = "Install Godot."

[xvfb-run]
kind = "program"
required = false
find = ["xvfb-run"]
needed_by = "tests"
get = "Install xvfb."

[python]
kind = "python"
required = true
min_version = "3.11"
needed_by = "tests"
get = "Install Python."

[pillow]
kind = "python-module"
required = false
module = "PIL"
needed_by = "tests"
get = "pip install Pillow."
"""


def fake_seams(**overrides):
    """Host seams for a machine that has git (PATH) and Godot ($GODOT_BIN)."""
    seams = dict(
        environ={"GODOT_BIN": "/opt/godot"},
        which=lambda name: {"git": "/usr/bin/git"}.get(name),
        exists=lambda path: path == "/opt/godot",
        glob_home=lambda pattern: [],
        probe=lambda argv: {
            "/usr/bin/git": "git version 2.43.0",
            "/opt/godot": "4.7.2.stable.official.abc",
        }.get(argv[0], ""),
        python_version=(3, 12, 3),
        module_version=lambda module: None,
    )
    seams.update(overrides)
    return seams


CORE_TEXT = """
[python]
kind = "python"
required = true
min_version = "3.11"
needed_by = "everything"
get = "Install Python."

[git]
kind = "program"
required = true
find = ["git"]
version_args = ["--version"]
needed_by = "core's commands"
get = "Install git."
"""


MEDIA_TEXT = """
[ffmpeg]
kind = "program"
required = true
find = ["ffmpeg"]
version_args = ["-version"]
needed_by = "media clip"
get = "Install ffmpeg."
"""


GODOT_TEXT = """
[godot]
kind = "program"
required = true
find = ["godot"]
env = "GODOT_BIN"
version_args = ["--version"]
needed_by = "the prove gates"
get = "Install Godot."

[git]
kind = "program"
required = true
find = ["git"]
version_args = ["--version"]
needed_by = "the lint writers"
get = "Install git."

[xvfb-run]
kind = "program"
required = false
find = ["xvfb-run"]
needed_by = "display-mode gates"
get = "Install xvfb."
"""


SHOT_TEXT = """
[xvfb-run]
kind = "program"
required = true
find = ["xvfb-run"]
needed_by = "shot capture in this fixture"
get = "Install xvfb."
"""


class _FakeOut:
    def __init__(self):
        self.lines: list[str] = []

    def line(self, text):
        self.lines.append(text)


class _FakeCtx:
    def __init__(self):
        self.out = _FakeOut()


PYTHON_ONLY_TEXT = """
[python]
kind = "python"
required = true
min_version = "3.11"
needed_by = "everything"
get = "Install Python."
"""


PLANT_TEXT = """
[planted-missing-program-zzz]
kind = "program"
required = true
find = ["planted-missing-program-zzz"]
needed_by = "the plant fixture"
get = "It does not exist; that is the point of the plant."
"""


CARRIED_GIT_TEXT = """
[git]
kind = "program"
required = true
find = ["git"]
version_args = ["--version"]
needed_by = "this tree's own workflow"
get = "Install git."
"""


class _RootedCtx:
    """A handler ctx carrying a --root arg (the CLI's shape)."""

    def __init__(self, root):
        self.out = _FakeOut()
        self.args = type("Args", (), {"root": root})()


def invoked_programs(roots) -> tuple[set[str], set[str]]:
    """(program names, find_program dep names) the code under ``roots``
    invokes, from its AST.

    Covers the shapes the codebase uses: a literal argv list whose
    first element is a string (``subprocess.run(["git", ...])``), a
    literal ``shutil.which("name")`` lookup, and a literal
    ``find_program("name")`` resolution (the manifest-driven finder —
    the dep name, not a program name). Programs reached through a
    variable that is none of those are not literal call sites — see
    the deps PR for that limit.
    """
    programs: set[str] = set()
    finder_names: set[str] = set()
    paths = [p for root in roots for p in sorted(root.rglob("*.py"))]
    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            func = node.func
            attr = func.attr if isinstance(func, ast.Attribute) else ""
            bare = func.id if isinstance(func, ast.Name) else ""
            owner = ""
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                owner = func.value.id
            first = node.args[0]
            literal = (
                first.value
                if isinstance(first, ast.Constant)
                and isinstance(first.value, str)
                else None
            )
            if owner == "shutil" and attr == "which":
                if literal is not None:
                    programs.add(literal)
            elif owner == "subprocess" and attr in (
                "run", "Popen", "call", "check_call", "check_output",
            ):
                if isinstance(first, (ast.List, ast.Tuple)) and first.elts:
                    head = first.elts[0]
                    if isinstance(head, ast.Constant) and isinstance(head.value, str):
                        programs.add(head.value)
            elif attr == "find_program" or bare == "find_program":
                if literal is not None:
                    finder_names.add(literal)
    return programs, finder_names
