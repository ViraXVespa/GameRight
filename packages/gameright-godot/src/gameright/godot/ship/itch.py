from __future__ import annotations
import json
import re
from pathlib import Path
from gameright.core.changelog import (
    EntryError,
    base_from,
    derive_version,
    git_tags,
    load_entries,
    read_mode,
)
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    ship_config,
)
from gameright.godot.shipengine import (
    engine_face,
    find_ship_godot,
    templates_problem as _templates_problem,
    templates_version,
)


def parse_preset_details(text: str) -> list[dict]:
    """One dict per preset: name, platform, export_path, embed_pck.

    parse_presets reads names only; the itch path also needs where a
    preset promises to write (its export_path) and whether the .pck
    travels inside the binary (binary_format/embed_pck in the
    preset's options) — together they name the artifacts an export
    must verify. embed_pck is None when the options do not name it.
    """
    presets: list[dict] = []
    current: dict | None = None
    in_options = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            match = re.match(r"\[preset\.(\d+)(\.options)?\]", stripped)
            if match and not match.group(2):
                current = {
                    "name": "",
                    "platform": "",
                    "export_path": "",
                    "embed_pck": None,
                }
                presets.append(current)
                in_options = False
            elif match:
                in_options = True
            else:
                current = None
                in_options = False
            continue
        if current is None:
            continue
        key, sep, value = stripped.partition("=")
        if not sep:
            continue
        key = key.strip()
        value = value.strip().strip('"')
        if in_options:
            if key.endswith("embed_pck"):
                current["embed_pck"] = value == "true"
        elif key in ("name", "platform", "export_path"):
            current[key] = value
    return presets


def _project_name(root: Path) -> str:
    """The game's display name from project.godot, else the folder name."""
    project = root / "project.godot"
    if project.is_file():
        text = project.read_text(encoding="utf-8", errors="replace")
        match = re.search(r'(?m)^config/name\s*=\s*"([^"]+)"', text)
        if match and match.group(1).strip():
            return match.group(1).strip()
    return root.name


def _godot_templates_version(exe: Path) -> tuple[str, str]:
    """(templates folder version, problem) for a Godot binary.

    4.7.2 stays ``4.7.2.stable``; 4.8's two-part string
    (``4.8.stable.official.<hash>``) is ``4.8.stable``.
    """
    return templates_version(exe)


def _ship_version(root: Path) -> tuple[str, str, str]:
    """(label, source, problem): the version an itch build stamps.

    The changelog scheme, as the game pipeline runs it: the tree's
    root version.json once a release has stamped it (a "version"
    other than the 0.0.0 placeholder), else the derived next
    version — the changelog's newest release raised by the largest
    pending entry bump, or that newest release itself when nothing
    pends. Derivation reuses gameright.core.changelog, the same
    machinery `gameright doc changelog next` reports.
    """
    stamped = root / "version.json"
    if stamped.is_file():
        try:
            data = json.loads(stamped.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            return "", "", f"version.json is present but cannot be read ({exc})"
        if isinstance(data, dict):
            value = str(data.get("version") or data.get("label") or "").strip()
            if value and value != "0.0.0":
                return value, "version.json", ""
    changelog_path = root / "CHANGELOG.md"
    text = ""
    if changelog_path.is_file():
        try:
            text = changelog_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            return "", "", f"CHANGELOG.md cannot be read ({exc})"
    entries, problems = load_entries(
        root / "changelog" / "unreleased", require_kind=False
    )
    if problems:
        return "", "", (
            f"the pending changelog entries cannot be read: {problems[0]}"
        )
    try:
        base, source = base_from(git_tags(root), text)
    except EntryError as exc:
        return "", "", (
            f"no version source: {exc}. Stamp version.json at the "
            "tree root, or set up the changelog scheme (CHANGELOG.md "
            "plus changelog/unreleased/ entries)."
        )
    mode, mode_problem = read_mode(root / "changelog")
    if mode_problem:
        return "", "", mode_problem
    nxt = derive_version(base, entries, mode)
    if nxt is not None:
        return str(nxt), f"derived next version (base {base} from {source})", ""
    return str(base), f"the changelog's newest release (from {source})", ""


def _pages_only_refusal(root: Path, command: str) -> Found | None:
    """The refusal for a pages-only command on an itch-target tree.

    postexport stamps Web exports and notes publishes onto a Pages
    site; on a tree whose declared target is itch, either would put
    Web stamping on a platform build — refused in plain words,
    naming the target, before anything is written. A ship section
    that cannot be read refuses the same way: the declaration is
    what decides which target's machinery is safe to run.
    """
    config, problem = ship_config(root)
    if problem:
        return Found(
            lines=[
                problem,
                f"ship {command} did not run: the tree's ship "
                "declaration must be readable before its target can "
                "be honoured.",
            ],
            status="FAIL",
            fields={"found": 0, "error": "ship-config"},
        )
    if config["target"] == "itch":
        return Found(
            lines=[
                f"This tree's ship target is itch (design/routes.yaml), "
                f"and ship {command} is a pages-target command — it "
                "works on Web exports and Pages sites only.",
                "Nothing was written. The itch path is `gameright "
                "ship export` (and `gameright ship check` proves the "
                "tree is ready for it).",
            ],
            status="FAIL",
            fields={"found": 0, "target": "itch", "error": "wrong-target"},
        )
    return None


def _not_ready(
    header: str, problems: list[str], notes: list[str], fields: dict
) -> Found:
    """The ship check's not-ready verdict: every problem listed,
    the notes after them — the shape both target checks (the
    content site and the Godot target) return."""
    lines = [
        header,
        "this tree is NOT ready to export:",
        *[f"  problem: {problem}" for problem in problems],
        *notes,
    ]
    return Found(
        lines=lines, status="FAIL", fields={**fields, "problems": len(problems)}
    )
