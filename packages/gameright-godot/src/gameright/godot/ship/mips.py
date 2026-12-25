from __future__ import annotations
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    ship_config,
)


# The folders mips flips when a tree declares no mip_dirs of its
# own: the conventional Godot texture homes. They are a stated
# default, not a silent one — the command names them in its output
# and help, and a tree's ship section (mip_dirs in
# design/routes.yaml) replaces them wholesale.
DEFAULT_MIP_DIRS = (
    "assets/sprites",
    "assets/tiles",
    "assets/props",
    "assets/fx",
)


MIP_FLAG = "mipmaps/generate"


MIP_ON = "mipmaps/generate=true"


def _mip_dirs(root: Path) -> tuple[tuple[str, ...], bool, str]:
    """(dirs, declared, problem) for the tree's mip folders.

    The ship section's mip_dirs when the tree declares them
    (declared=True), the named defaults when it does not, and the
    ship config's problem when the declaration cannot be read —
    a broken declaration is reported, never defaulted past.
    """
    config, problem = ship_config(root)
    if problem:
        return DEFAULT_MIP_DIRS, False, problem
    if config["mip_dirs"] is not None:
        return config["mip_dirs"], True, ""
    return DEFAULT_MIP_DIRS, False, ""


def _mip_dirs_line(dirs: tuple[str, ...], declared: bool) -> str:
    """The output line naming the folders in force, and their source."""
    if declared:
        return (
            f"import folders: {', '.join(dirs)} "
            "(declared as mip_dirs in the ship section of "
            "design/routes.yaml)"
        )
    return (
        f"import folders: {', '.join(dirs)} "
        "(the defaults — declare mip_dirs in the ship section of "
        "design/routes.yaml to use other folders)"
    )


def _is_texture_import(text: str) -> bool:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("importer="):
            return stripped.split("=", 1)[1].strip().strip('"') == "texture"
    return False


def _enable_mips(text: str) -> tuple[str, str]:
    """Return (new_text, action): 'on' | 'already' | 'insert'.

    The demo's rule: inside [params], flip an off value to true, or
    insert the flag at the end of the section when it is absent.
    """
    lines = text.splitlines(keepends=True)
    if not lines:
        return text, "already"
    out: list[str] = []
    found = False
    changed = False
    in_params = False
    params_done = False
    for line in lines:
        raw = line.splitlines()[0] if line.endswith(("\n", "\r")) else line
        stripped = raw.strip()
        if stripped == "[params]":
            in_params = True
            out.append(line)
            continue
        if stripped.startswith("[") and stripped.endswith("]") and stripped != "[params]":
            if in_params and not found and not params_done:
                nl = "\r\n" if raw.endswith("\r") or line.endswith("\r\n") else "\n"
                out.append(MIP_ON + nl)
                found = True
                changed = True
                params_done = True
            in_params = False
            out.append(line)
            continue
        if stripped.startswith(MIP_FLAG + "="):
            found = True
            if stripped in ("mipmaps/generate=true", "mipmaps/generate=1"):
                out.append(line)
            else:
                ending = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
                out.append(MIP_ON + ending)
                changed = True
            continue
        out.append(line)
    if in_params and not found:
        nl = "\n"
        if lines and lines[-1].endswith("\r\n"):
            nl = "\r\n"
        elif lines and lines[-1].endswith("\n"):
            nl = "\n"
        out.append(MIP_ON + nl)
        changed = True
    new = "".join(out)
    if not changed:
        return text, "already"
    if MIP_FLAG + "=" in text:
        return new, "on"
    return new, "insert"


def _mip_imports(
    root: Path, dirs: tuple[str, ...] = DEFAULT_MIP_DIRS
) -> list[Path]:
    found: list[Path] = []
    for name in dirs:
        folder = root / name
        if folder.is_dir():
            found.extend(sorted(folder.rglob("*.import")))
    return found


def apply_mips(
    root: Path,
    write: bool,
    dirs: tuple[str, ...] = DEFAULT_MIP_DIRS,
) -> tuple[dict[str, int], list[tuple[str, str]]]:
    """(counts by action, [(action, repo-relative path)] for changes)."""
    counts = {"on": 0, "insert": 0, "already": 0, "skip": 0}
    changed: list[tuple[str, str]] = []
    for path in _mip_imports(root, dirs):
        text = path.read_bytes().decode("utf-8")
        if not _is_texture_import(text):
            counts["skip"] += 1
            continue
        new, action = _enable_mips(text)
        counts[action] += 1
        if action in ("on", "insert"):
            changed.append((action, path.relative_to(root).as_posix()))
            if write and new != text:
                path.write_text(new, encoding="utf-8", newline="")
    return counts, changed


def build_mips(root: Path, check_only: bool) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the texture imports")
    dirs, declared, problem = _mip_dirs(root)
    if problem:
        return Found(
            lines=[
                problem,
                "ship mips did not run: fix the ship section in "
                "design/routes.yaml first.",
            ],
            status="FAIL",
            fields={"files": 0, "found": 0, "error": "ship-config"},
        )
    folders_line = _mip_dirs_line(dirs, declared)
    paths = _mip_imports(root, dirs)
    if not paths:
        return Found(
            lines=[
                f"No .import files under the import folders in {root} "
                f"({', '.join(dirs)}).",
                folders_line,
                "There is nothing to flip; imports outside these "
                "folders are left alone by design.",
            ],
            fields={"files": 0, "found": 0, "mip_dirs": ", ".join(dirs)},
        )
    counts, changed = apply_mips(root, write=not check_only, dirs=dirs)
    lines = [folders_line]
    lines.extend(f"{action}\t{rel}" for action, rel in changed)
    summary = (
        f"mipmaps generate=true flipped={counts['on']} inserted={counts['insert']} "
        f"already={counts['already']} skipped={counts['skip']} files={len(paths)}"
    )
    lines.append(summary)
    if check_only:
        if changed:
            lines.append(
                f"{len(changed)} import(s) would change — the export step "
                "flips these before exporting; a clean release tree has none pending."
            )
            return Found(
                lines=lines,
                status="FAIL",
                fields={
                    "flipped": counts["on"],
                    "inserted": counts["insert"],
                    "already": counts["already"],
                    "files": len(paths),
                    "pending": len(changed),
                    "found": 1,
                    "mip_dirs": ", ".join(dirs),
                },
            )
        lines.append("No import is waiting on the flip.")
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "flipped": counts["on"],
            "inserted": counts["insert"],
            "already": counts["already"],
            "files": len(paths),
            "found": 1,
            "mip_dirs": ", ".join(dirs),
        },
    )


def mips_command(ctx) -> tuple[str, dict]:
    found = build_mips(_root(ctx), bool(getattr(ctx.args, "check", False)))
    ctx.out.extend(found.lines)
    return found.status, found.fields
