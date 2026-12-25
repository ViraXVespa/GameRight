from __future__ import annotations
from pathlib import Path
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _fail, _missing_root, _pass, _rel, code_roots, git_stand_down


class Refused(Exception):
    """A plain-words refusal: the handler turns it into a FAIL result."""


def _tree_root(ctx, anchor: Path | None = None) -> Path:
    """The target tree: --root when given, else the anchor file's project.

    The demo's lint tools default to the project the target file lives
    in (walk up to project.godot); --root overrides.
    """
    arg = getattr(ctx.args, "root", None)
    if arg:
        return Path(str(arg)).expanduser().resolve()
    if anchor is not None:
        return project_root(anchor)
    return Path.cwd()


def _under_root(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _write_all(writes: dict[Path, bytes]) -> dict[Path, bytes | None]:
    """Write every file or none: stage to temp siblings, then rename over.

    Returns the backups ({path: original bytes, or None when the file
    did not exist}) so a later check can still roll the write back.
    On any OSError the originals are restored and the error re-raised.
    """
    backups: dict[Path, bytes | None] = {}
    staged: list[tuple[Path, Path]] = []
    try:
        for path, data in writes.items():
            backups[path] = path.read_bytes() if path.is_file() else None
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".wdb-tmp")
            tmp.write_bytes(data)
            staged.append((tmp, path))
        for tmp, path in staged:
            tmp.replace(path)
    except OSError:
        _restore(backups)
        for tmp, _ in staged:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    return backups


def _restore(backups: dict[Path, bytes | None]) -> None:
    """Put back what _write_all (or a move) overwrote; best effort per file.

    Files that did not exist are removed, and directories the write
    created are removed again while they stand empty (deepest first),
    so a rolled-back op leaves the tree as it was.
    """
    emptied: list[Path] = []
    for path, data in backups.items():
        try:
            if data is None:
                path.unlink(missing_ok=True)
                emptied.append(path.parent)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        except OSError:
            pass
    for d in sorted(set(emptied), key=lambda p: len(p.parts), reverse=True):
        try:
            d.rmdir()  # only succeeds while the directory is empty
        except OSError:
            pass


SKIP_PARTS = ("archives", ".archive_worktrees")  # top-level dirs every walker skips


LIVE_GD_DIRS = DEFAULT_CODE_ROOTS  # the default live set; a tree may declare its own (design/routes.yaml code_roots)


def iter_gd(root: Path, *, sub: str = "scripts") -> list[Path]:
    """Live .gd files under root/sub (archives and worktrees skipped), sorted."""
    base = root / sub
    if not base.is_dir():
        return []
    return sorted(
        p
        for p in base.rglob("*.gd")
        if p.is_file() and p.relative_to(root).parts[0] not in SKIP_PARTS
    )


def live_gd(root: Path) -> list[Path]:
    """Every live .gd: game + debug code under the tree's code roots,
    no folder exempt. The roots are the tree's declared code roots
    (core's code_roots, shared with code-map check and script-cap);
    a declaration that cannot be read falls back to the default set
    here — the verdict consumers refuse that same declaration
    plainly, so the tree is never silently green overall."""
    roots, problem = code_roots(root)
    if problem:
        roots = list(LIVE_GD_DIRS)
    return sorted(p for d in roots for p in iter_gd(root, sub=d))


def project_root(p: Path) -> Path:
    for d in [p.resolve().parent, *p.resolve().parents]:
        if (d / "project.godot").is_file():
            return d
    return Path.cwd()
