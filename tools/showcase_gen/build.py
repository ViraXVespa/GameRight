from __future__ import annotations
import json
import re
from pathlib import Path
from .catalog import catalog_stamp, parse_catalog
from .render import render_site


def _version(root: Path) -> str:
    match = re.search(
        r'^version\s*=\s*"([^"]+)"',
        (root / "pyproject.toml").read_text(encoding="utf-8"),
        re.M,
    )
    return match.group(1) if match else "unknown"


def _catalog_text(root: Path) -> str:
    """The catalog text the build stands on. A materialization
    standing in the tree is read as it stands; where none
    stands, the catalog renders from its sources on demand —
    the command registry, through the generator's own render
    (GR #2027: the catalog stands unversioned, so no build
    reads a committed copy; the publish build and the
    test-time build carry the one form)."""
    path = root / "generated" / "catalog.md"
    if path.is_file():
        return path.read_text(encoding="utf-8")
    from gameright.core.generate.render import catalog_md
    from gameright.core.registry import load_registry

    return catalog_md(load_registry())


def _load_framing(root: Path) -> dict:
    """The framing, composed. The authored shell (departments and
    prose) stands in ``framing-shell.json``; each command's entry
    rides as its own fragment at ``framing/<command id>.json``,
    carried by the landing that births or changes the command, and
    the commands table composes here — at the build the publish
    already runs — in sorted command-id order (GR #2232: no
    landing edits a shared registry file, so two command landings
    in the same hours cannot conflict on one). No consumer reads
    the commands table for order: cards render in catalog order
    and look entries up by id."""
    showcase_dir = root / "tools" / "showcase"
    framing = json.loads(
        (showcase_dir / "framing-shell.json").read_text(encoding="utf-8")
    )
    commands: dict[str, dict] = {}
    for path in sorted((showcase_dir / "framing").glob("*.json")):
        commands[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    framing["commands"] = commands
    return framing


def load_inputs(root: Path) -> tuple[list[dict], dict, dict[str, str], str]:
    groups = parse_catalog(_catalog_text(root))
    framing = _load_framing(root)
    examples: dict[str, str] = {}
    examples_dir = root / "tools" / "showcase" / "examples"
    if examples_dir.is_dir():
        for path in sorted(examples_dir.glob("*.txt")):
            examples[path.stem] = path.read_text(encoding="utf-8")
    return groups, framing, examples, _version(root)


def validate(
    groups: list[dict],
    framing: dict,
    examples: dict[str, str],
    root: Path | None = None,
) -> list[str]:
    """Plain-words problems; empty means the floor is complete and honest."""
    problems: list[str] = []
    catalog_ids = [c["id"] for g in groups for c in g["commands"]]
    catalog_set = set(catalog_ids)
    if len(catalog_ids) != len(catalog_set):
        problems.append("the catalog itself lists a command twice")
    departments = framing.get("departments", {})
    for group in groups:
        if group["group"] not in departments:
            problems.append(f"department {group['group']} has no framing entry")
    if root is not None:
        docs_paths = {dept.get("docs") for dept in departments.values()}
        for entry in framing.get("commands", {}).values():
            if entry.get("docs"):
                docs_paths.add(entry["docs"])
        for docs in sorted(p for p in docs_paths if p):
            if not (root / docs).is_file():
                problems.append(f"framing links docs page {docs}, which is not in the repo")
    for name in departments:
        if name not in {g["group"] for g in groups}:
            problems.append(f"framing names department {name}, which the catalog does not have")
    framing_commands = framing.get("commands", {})
    for command_id in catalog_set:
        entry = framing_commands.get(command_id)
        if entry is None:
            problems.append(f"command {command_id} has no framing entry (an example or a produces line)")
            continue
        names = entry.get("examples", [])
        if not names and not entry.get("produces"):
            problems.append(f"command {command_id} is framed with neither an example nor a produces line")
        package = entry.get("package")
        if package is not None and not (isinstance(package, str) and package.strip()):
            problems.append(f"command {command_id} declares an empty package override")
        for name in names:
            if name not in examples:
                problems.append(f"command {command_id} names example {name}, which is not in tools/showcase/examples/")
            elif "RESULT " not in examples[name]:
                problems.append(f"example {name} carries no RESULT line — it does not look like captured command output")
    for command_id in framing_commands:
        if command_id not in catalog_set:
            problems.append(f"framing names command {command_id}, which the catalog does not have")
    for situation in framing.get("situations", []):
        for name in situation.get("departments", []):
            if name not in departments:
                problems.append(f"situation {situation.get('n')} names department {name}, which has no framing entry")
    return problems


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------


def _build_site(
    root: Path,
) -> tuple[dict[str, str], list[str], list[dict], dict | None]:
    """build()'s workhorse, also returning the parsed catalog groups and
    the catalog's producer stamp, so main can report the command count
    and run --check against them without rendering or reading
    the catalog again."""
    groups, framing, examples, version = load_inputs(root)
    problems = validate(groups, framing, examples, root)
    catalog_text = _catalog_text(root)
    stamp = catalog_stamp(catalog_text)
    if stamp is None:
        problems.append(
            "the catalog carries no producer stamp — render it "
            "with `gameright setup merge-render` so the site can "
            "name the registry it was generated from"
        )
    if problems:
        return {}, problems, groups, stamp
    return (
        render_site(groups, framing, examples, version, stamp),
        [],
        groups,
        stamp,
    )


def build(root: Path) -> tuple[dict[str, str], list[str]]:
    files, problems, _groups, _stamp = _build_site(root)
    return files, problems
