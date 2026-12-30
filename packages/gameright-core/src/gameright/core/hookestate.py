"""``gameright setup hook-estate``: the runtime hook
estate's install and read-back (GR #2903).

The house's Muse runtime hooks — the definitions and
scripts standing in a home's ``hooks/`` — lived only on
one VM, unrecorded in any repo, invisible to every census
that walked the trees. That invisibility is the mechanism
that let six of them outlive the system they read (the
journal's readers, GR #2897's population): a census of the
repos cannot find what stands only in a home directory.
The Author's ruling (2026-12-30): the hooks are included
and documented as part of the setup process for Muse in
the repos.

The estate is therefore carried as data in this package —
``data/hook-estate/``: the standing definitions, their
scripts, and the archived records, with ``estate.md``
naming every member (its purpose, the surface it reads,
its failure form, its owning card, its standing). This
command is the setup act over that set. With no flag, the
install: every carried file is written into the target
home's ``hooks/`` in its standing form. A standing file
that differs from the carried one refuses the install in
plain words and nothing is written — the drifted friction
hook is the standing specimen (one copy in a repo's
tools/, its installed instance drifted in three lines,
nobody reading either) — and ``--force`` restates a
differing file from the carried copy. ``--check`` is the
drift read: every carried file read back against the
standing estate, every divergence named, and a file
standing on the machine that the carried set does not
name reported as unrecorded — a hook stood up on a
machine and never restated into the package is exactly
the defect this command exists to make visible, so the
duty travels with the act: a hook added or changed on a
machine is restated into the package in the same act.
``--uninstall`` removes the files standing as the carried
set carries them and leaves any other file exactly as it
stands.

The comparison's one exclusion, stated: a definition's
``created_at_ms`` and ``updated_at_ms`` are the runtime's
own bookkeeping stamps, restamped by the runtime's acts,
so a definition is read with those two fields set aside;
scripts and the archived records' remaining substance are
read byte-for-byte. What the estate does not carry: hook
state (cursors, fired sets), hook logs, and the runtime
itself — a fresh stand seeds its state by the hooks' own
forms, and the estate's index (``estate.md``) states the
boundary beside the set.
"""
from __future__ import annotations

import json
from importlib import resources
from pathlib import Path

from .found import Found

_PARTS = ("definitions", "scripts", "archive")
_STAMP_FIELDS = ("created_at_ms", "updated_at_ms")


def carried_files() -> dict[str, bytes]:
    """The carried estate: relative path -> content, read
    from the package's data. The index (``estate.md``) is
    the set's documentation, not a member of it."""
    base = resources.files("gameright.core") / "data" / "hook-estate"
    out: dict[str, bytes] = {}
    for part in _PARTS:
        folder = base / part
        for entry in sorted(folder.iterdir(), key=lambda e: e.name):
            if entry.is_file():
                out[f"{part}/{entry.name}"] = entry.read_bytes()
    return out


def _standing_files(home: Path) -> dict[str, bytes]:
    root = home / "hooks"
    out: dict[str, bytes] = {}
    for part in _PARTS:
        folder = root / part
        if folder.is_dir():
            for entry in sorted(folder.iterdir(), key=lambda e: e.name):
                if entry.is_file():
                    out[f"{part}/{entry.name}"] = entry.read_bytes()
    return out


def _same(rel: str, carried: bytes, standing: bytes) -> bool:
    if carried == standing:
        return True
    if rel.split("/", 1)[0] in ("definitions", "archive"):
        try:
            left = json.loads(carried)
            right = json.loads(standing)
        except ValueError:
            return False
        if isinstance(left, dict) and isinstance(right, dict):
            for name in _STAMP_FIELDS:
                left.pop(name, None)
                right.pop(name, None)
            return left == right
    return False


def _divergences(
    carried: dict[str, bytes], standing: dict[str, bytes]
) -> tuple[list[str], list[str], list[str]]:
    missing: list[str] = []
    differing: list[str] = []
    for rel, content in carried.items():
        if rel not in standing:
            missing.append(rel)
        elif not _same(rel, content, standing[rel]):
            differing.append(rel)
    unrecorded = [rel for rel in standing if rel not in carried]
    return missing, differing, unrecorded


def build_hook_estate(
    home: Path,
    *,
    check: bool = False,
    force: bool = False,
    uninstall: bool = False,
) -> Found:
    carried = carried_files()
    standing = _standing_files(home)
    found = Found()
    missing, differing, unrecorded = _divergences(carried, standing)
    root = home / "hooks"

    if check:
        for rel in missing:
            found.lines.append(f"hook estate: missing {rel}")
        for rel in differing:
            found.lines.append(f"hook estate: differs {rel}")
        for rel in unrecorded:
            found.lines.append(
                f"hook estate: unrecorded {rel} — stands on the "
                "machine, not in the carried estate; restate the "
                "estate in the act that stands it up"
            )
        found.fields = {
            "carried": len(carried),
            "missing": len(missing),
            "differing": len(differing),
            "unrecorded": len(unrecorded),
        }
        if missing or differing or unrecorded:
            found.status = "FAIL"
        else:
            found.status = "PASS"
            found.lines.append(
                f"hook estate: {len(carried)} files carried, "
                "the standing estate reads as carried"
            )
        return found

    if uninstall:
        removed = 0
        left: list[str] = []
        for rel, content in carried.items():
            if rel in standing:
                if _same(rel, content, standing[rel]):
                    (root / rel).unlink()
                    removed += 1
                else:
                    left.append(rel)
        for rel in left:
            found.lines.append(
                f"hook estate: left standing {rel} "
                "(differs from the carried form)"
            )
        found.lines.append(
            f"hook estate: removed {removed} files from {root}"
        )
        found.fields = {"removed": removed, "left": len(left)}
        found.status = "PASS"
        return found

    if differing and not force:
        for rel in differing:
            found.lines.append(
                f"hook estate: {rel} differs from the carried "
                "form — the install writes nothing; restate it "
                "by hand or run with --force"
            )
        found.fields = {"carried": len(carried), "differing": len(differing)}
        found.status = "FAIL"
        return found

    written = 0
    restated = 0
    stood = 0
    for rel, content in carried.items():
        target = root / rel
        if rel not in standing:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            if rel.startswith("scripts/"):
                target.chmod(0o755)
            written += 1
        elif _same(rel, content, standing[rel]):
            stood += 1
        else:
            target.write_bytes(content)
            if rel.startswith("scripts/"):
                target.chmod(0o755)
            restated += 1
    found.lines.append(
        f"hook estate: {len(carried)} files carried — "
        f"{written} written, {restated} restated, {stood} "
        f"already standing in {root}"
    )
    if unrecorded:
        for rel in unrecorded:
            found.lines.append(
                f"hook estate: unrecorded {rel} — stands on the "
                "machine, not in the carried estate; restate the "
                "estate in the act that stands it up"
            )
    found.fields = {
        "carried": len(carried),
        "written": written,
        "restated": restated,
        "stood": stood,
        "unrecorded": len(unrecorded),
    }
    found.status = "PASS"
    return found


def hook_estate(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup hook-estate``."""
    home_arg = getattr(ctx.args, "home", None)
    home = Path(home_arg).expanduser() if home_arg else Path.home()
    found = build_hook_estate(
        home,
        check=bool(getattr(ctx.args, "check", False)),
        force=bool(getattr(ctx.args, "force", False)),
        uninstall=bool(getattr(ctx.args, "uninstall", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
