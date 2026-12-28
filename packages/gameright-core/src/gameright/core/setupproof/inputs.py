from __future__ import annotations
import hashlib
import subprocess
from pathlib import Path
from .. import __version__, deps, scenarioprofile
from ..found import _git, _missing_root, _root, code_roots
from ..found.codemaprows import codemap_rows_files
from ..doclayout import tree_path


NOTES_REL = "SETUP_NOTES.md"


MARK_START = "<!-- gameright-proof:start -->"


MARK_END = "<!-- gameright-proof:end -->"


# The closing checks (docs/adopting.md, "Check your
# adoption"), as (step id, argv, input-set key). The argv
# carries the documented flags; `--root` is appended at
# dispatch when the command declares one.
STEPS: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("prove contracts", ("prove", "contracts"), "registry"),
    ("prove gd-load", ("prove", "gd-load", "--all"), "gd-load"),
    ("doc changelog next", ("doc", "changelog", "next"), "changelog"),
    ("prove load-graph", ("prove", "load-graph"), "load-graph"),
    ("doc code-map check", ("doc", "code-map", "check"), "code-map"),
    ("shot flows", ("shot", "flows"), "flows"),
    ("shot gaps", ("shot", "gaps"), "gaps"),
)


# Steps that are never skipped, by name, with the reason
# the docs state. They are part of the closing set; the
# proof record carries the exclusion so a reader of the
# record alone sees the whole set and its disposition.
EXCLUDED: tuple[tuple[str, str], ...] = (
    (
        "prove deps",
        "its subject is this machine's installed program set — "
        "fingerprinting it would mean probing every program, "
        "which is the check itself; always re-run",
    ),
    (
        "look xref",
        "its argument is a name from the session's own code, "
        "chosen per session — there is no fixed input set to "
        "fingerprint; always re-run",
    ),
    (
        "look context",
        "its argument is a keyword the session chooses — "
        "there is no fixed input set to fingerprint; "
        "always re-run",
    ),
)


# The never-skipped steps that take one of the session's
# own choices as their positional: the step id maps to
# the --run argument carrying the choice. Every other
# never-skipped step's argv is its id alone — an excluded
# step's id is its command's address (group, name).
EXCLUDED_POSITIONAL: dict[str, str] = {
    "look xref": "name",
    "look context": "keyword",
}


def excluded_argv(
    step_id: str, choices: dict[str, str | None]
) -> list[str]:
    """One never-skipped step's argv: its id is the
    command's address; the lookups carry the session's
    named choice after it. ``--root`` is appended at
    dispatch when the command declares one, the recorded
    steps' own dispatch rule."""
    argv = step_id.split(" ")
    positional = EXCLUDED_POSITIONAL.get(step_id)
    if positional is not None:
        argv = argv + [choices.get(positional) or ""]
    return argv


def closing_excluded(
    scenario_name: str | None,
) -> tuple[tuple[str, str], ...]:
    """The closing set's never-skipped steps for a tree
    serving ``scenario_name`` (issue #556): the standing
    exclusions, plus the recorded profile's own additions
    — the shared profile's coordination verification
    steps. A solo tree and a tree with no recorded
    scenario carry the standing set alone."""
    if scenario_name is None:
        return EXCLUDED
    return EXCLUDED + scenarioprofile.PROFILES[scenario_name].closing_extra


# The code-map check's live-file suffixes (gameright.doc's
# FILE_SUFFIXES, mirrored: core does not import the doc
# toolset — the same kept-local arrangement as the
# starter's routed-ref extraction).
CODE_SUFFIXES = (
    ".gd", ".tscn", ".json", ".py", ".html", ".cfg", ".yml", ".yaml",
)


FLOWS_REL = "tools/data/shot-flows"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _files_hash(root: Path, paths: list[Path]) -> str:
    """One input group's fingerprint: sorted relative
    paths, each path and its bytes NUL-separated."""
    h = hashlib.sha256()
    for path in sorted(paths, key=lambda p: p.relative_to(root).as_posix()):
        h.update(path.relative_to(root).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(path.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def _walk_files(root: Path, folder: Path, suffixes: tuple[str, ...]) -> list[Path]:
    if not folder.is_dir():
        return []
    found = []
    for path in folder.rglob("*"):
        if ".git" in path.parts:
            continue
        if path.is_file() and path.suffix in suffixes:
            found.append(path)
    return found


def _godot_version() -> str:
    """The host Godot version string, resolved through the
    deps system's shared finder (the manifest's env var,
    PATH, pinned home install — the resolution the gates
    themselves use); "absent" when no Godot resolves. A
    version probe only — the gd-load check is not run."""
    exe = deps.find_program("godot")
    if exe is None:
        return "absent"
    try:
        proc = subprocess.run(
            [str(exe), "--version"], capture_output=True, text=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError):
        return "absent"
    line = (proc.stdout or "").strip().splitlines()
    return line[0].strip() if line else "absent"


def _git_tags(root: Path) -> str:
    code, out, _ = _git(root, "tag", "--list", timeout=30)
    if code != 0:
        return "no-git"
    return "\n".join(sorted(out.split()))


def input_groups(root: Path, key: str, registry) -> list[tuple[str, str]]:
    """One step's input groups: (name, group hash) in a
    stable order. The group names are the words the STALE
    render names, and the words the docs' table uses."""
    if key == "registry":
        ids = sorted(f"{c.group} {c.name}" for c in registry.commands())
        return [("the installed command registry", _sha("\n".join(ids)))]
    if key == "gd-load":
        groups = []
        project = root / "project.godot"
        groups.append((
            "project.godot",
            _files_hash(root, [project] if project.is_file() else []),
        ))
        groups.append((
            "the .gd files",
            _files_hash(root, _walk_files(root, root, (".gd",))),
        ))
        groups.append(("the Godot program version", _sha(_godot_version())))
        return groups
    if key == "changelog":
        changelog = root / "CHANGELOG.md"
        unreleased = root / "changelog" / "unreleased"
        entries = (
            sorted(p for p in unreleased.iterdir() if p.is_file())
            if unreleased.is_dir() else []
        )
        return [
            ("CHANGELOG.md", _files_hash(
                root, [changelog] if changelog.is_file() else [])),
            ("the unreleased entries", _files_hash(root, entries)),
            ("the git tags", _sha(_git_tags(root))),
        ]
    if key == "load-graph":
        groups = []
        routes = tree_path(root, 'design') / "routes.yaml"
        groups.append((
            "design/routes.yaml",
            _files_hash(root, [routes] if routes.is_file() else []),
        ))
        for folder in ("design", "protocol", "docs"):
            groups.append((
                f"the {folder}/ docs",
                _files_hash(root, _walk_files(root, root / folder, (".md",))),
            ))
        return groups
    if key == "code-map":
        # The check's inputs are the rows and claims — the
        # source's content (GR #2027): the authored rows
        # source where the tree carries the split, else
        # the map file itself.
        rows_file = tree_path(root, 'design') / "code-map-rows.md"
        map_file = tree_path(root, 'design') / "code-map.md"
        # The rows may stand as fragments (GR #2493): the
        # check's input set is every file the rows compose
        # from — the head and each fragment — so a fragment
        # edit moves the hash as a rows edit does.
        rows_files = codemap_rows_files(root)
        if rows_files:
            source_files = rows_files
            source_rel = "design/code-map-rows.md"
        else:
            source_files = [map_file] if map_file.is_file() else []
            source_rel = "design/code-map.md"
        roots, _problem = code_roots(root)
        universe: list[Path] = []
        for rel in roots:
            universe.extend(_walk_files(root, root / rel, CODE_SUFFIXES))
        return [
            (source_rel, _files_hash(root, source_files)),
            ("the code files under the code roots",
             _files_hash(root, universe)),
        ]
    if key in ("flows", "gaps"):
        folder = root / FLOWS_REL
        all_json = (
            sorted(p for p in folder.glob("*.json")) if folder.is_dir() else []
        )
        flows = [p for p in all_json if p.name != "states.json"]
        states = [p for p in all_json if p.name == "states.json"]
        if key == "flows":
            return [("the shot-flow files", _files_hash(root, flows))]
        return [
            ("states.json", _files_hash(root, states)),
            ("the shot-flow files", _files_hash(root, flows)),
        ]
    raise ValueError(f"unknown input set {key!r}")


def fingerprint(root: Path, key: str, registry) -> tuple[str, list[tuple[str, str]]]:
    """(step fingerprint, groups). The gameright version
    heads the serialisation: it is an input to every step,
    and its change invalidates the whole record."""
    groups = input_groups(root, key, registry)
    serial = f"gameright={__version__}\n" + "\n".join(
        f"{name}={digest}" for name, digest in groups
    )
    return _sha(serial), groups
