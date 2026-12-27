from __future__ import annotations
import sys
from pathlib import Path
from ..found import Found, _git, _missing_root, _root, code_roots, git_stand_down
from .surfaces import ATTRIBUTES_REL, BLOCK_BEGIN, BLOCK_END, BLOCK_HEADER, DRIVER_NAME, GeneratedSurface, branch_rendered, surface_generated


def _attributes_block(declared: dict[str, GeneratedSurface]) -> str:
    """The .gitattributes block the install maintains: one
    line per declared pattern, surfaces in name order. Only
    the branch-rendered surfaces are routed (GR #2027): a
    publish-rendered surface's files do not ride in a branch,
    so there is no branch merge for the driver to own — the
    publish renders them from the landed tree."""
    lines = [BLOCK_BEGIN, BLOCK_HEADER]
    for key in sorted(branch_rendered(declared)):
        for pattern in declared[key].patterns:
            lines.append(f"{pattern} merge={DRIVER_NAME}")
    lines.append(BLOCK_END)
    return "\n".join(lines) + "\n"


def _splice_block(existing: str | None, block: str | None) -> str:
    """A .gitattributes text with the driver's block replaced
    (or, when block is None, removed); every other line stands
    as it was."""
    if existing is None:
        return block or ""
    kept: list[str] = []
    lines = existing.splitlines(keepends=True)
    i = 0
    while i < len(lines):
        if lines[i].rstrip("\n") == BLOCK_BEGIN:
            while i < len(lines) and lines[i].rstrip("\n") != BLOCK_END:
                i += 1
            i += 1  # the end marker itself
            continue
        kept.append(lines[i])
        i += 1
    text = "".join(kept)
    if block is None:
        return text
    if text and not text.endswith("\n"):
        text += "\n"
    if text:
        text += "\n"
    return text + block


def _driver_command() -> str:
    """The merge-driver command the clone's config records:
    this interpreter, this module, git's substitutions."""
    return f'"{sys.executable}" -m gameright.core.mergeregen %O %A %B %L %P'


def install_driver(root: Path, *, uninstall: bool = False) -> Found:
    """Wire (or unwire) this clone's generated-file merge
    driver: the .gitattributes block for the tree's declared
    generated paths, and the git config naming the driver.

    The attributes are committed state — they travel with the
    tree and name the driver every clone must wire; the config
    is the clone's own, written here once per clone and never
    committed. Re-running rewrites the same values.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to wire the merge driver in")
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not inside a git working tree, so "
                "there is no clone here to wire the merge driver "
                "into. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    top = Path(out.strip())
    declared, problems = surface_generated(top)
    if problems:
        lines = ["The tree's generated surfaces could not be read:"]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append("Nothing was written.")
        return Found(lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"})
    attributes = top / ATTRIBUTES_REL
    existing = (
        attributes.read_text(encoding="utf-8") if attributes.is_file() else None
    )
    if uninstall:
        text = _splice_block(existing, None)
        if existing is not None:
            if text.strip():
                attributes.write_text(text, encoding="utf-8")
            else:
                attributes.unlink()
        for key in (f"merge.{DRIVER_NAME}.driver", f"merge.{DRIVER_NAME}.name"):
            _git(top, "config", "--unset", key)
        return Found(
            lines=[
                "The merge driver's block is out of .gitattributes "
                "and its command is out of this clone's git "
                "config; generated files merge as text again "
                "until it is installed afresh."
            ],
            status="PASS",
            fields={"driver": DRIVER_NAME, "installed": 0},
        )
    if not declared:
        return Found(
            lines=[
                "This tree declares no generated surface with a "
                "render — no roadmap, registry, code map, "
                "baselines, workflows or showcase stand in it "
                "— so there is no generated "
                "file for a merge driver to own. Nothing was "
                "written."
            ],
            status="FAIL",
            fields={"error": "nothing-to-wire"},
        )
    block = _attributes_block(declared)
    attributes.write_text(_splice_block(existing, block), encoding="utf-8")
    for key, value in (
        (f"merge.{DRIVER_NAME}.name", "generated files: regenerate on the merged tree"),
        (f"merge.{DRIVER_NAME}.driver", _driver_command()),
    ):
        code, _out, err = _git(top, "config", key, value)
        if code != 0:
            return Found(
                lines=[
                    f"git config {key} failed: {err.strip()} The "
                    ".gitattributes block stands written; wire "
                    "the config by hand or run the install again."
                ],
                status="FAIL",
                fields={"error": "config-failed"},
            )
    routed = branch_rendered(declared)
    patterns = sum(len(surface.patterns) for surface in routed.values())
    lines = [
        f".gitattributes now routes {patterns} generated "
        f"pattern(s) across {len(routed)} surface(s) "
        f"({', '.join(sorted(routed))}) to the {DRIVER_NAME} "
        "merge driver, and this clone's git config names its "
        "command:",
        f"  merge.{DRIVER_NAME}.driver = {_driver_command()}",
        "A merge that touches a routed file stops on it with "
        "the reason said out loud; "
        "`gameright setup merge-driver --resolve` then "
        "regenerates every conflicted generated file from the "
        "merged sources and stages it.",
    ]
    merge_keys = sorted(
        key for key, surface in declared.items() if surface.placement == "publish"
    )
    if merge_keys:
        lines.append(
            "The publish-rendered surfaces ("
            + ", ".join(merge_keys)
            + ") are not routed: their outputs stand "
            "unversioned, so no branch merge owns them — "
            "they render at the Pages publish, and "
            "`gameright setup merge-render` renders them on "
            "demand in any tree (GR #2027)."
        )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "driver": DRIVER_NAME,
            "installed": 1,
            "surfaces": ",".join(sorted(routed)),
            "patterns": patterns,
        },
    )


def list_generated(root: Path) -> Found:
    """Print the tree's declared generated paths and the
    surfaces owning them (the --list read)."""
    if not root.is_dir():
        return _missing_root(root, "a tree to list generated files for")
    declared, problems = surface_generated(root)
    if problems:
        lines = ["The tree's generated surfaces could not be read:"]
        lines += [f"  problem: {problem}" for problem in problems]
        return Found(lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"})
    if not declared:
        return Found(
            lines=["This tree declares no generated surface with a render."],
            status="INFO",
            fields={"surfaces": 0},
        )
    lines: list[str] = []
    for key in sorted(declared):
        surface = declared[key]
        suffix = (
            " (rendered at the publish, GR #2027)"
            if surface.placement == "publish"
            else ""
        )
        for pattern in surface.patterns:
            lines.append(f"{pattern} — the {key} surface{suffix}")
    return Found(
        lines=lines,
        status="PASS",
        fields={"surfaces": len(declared)},
    )
