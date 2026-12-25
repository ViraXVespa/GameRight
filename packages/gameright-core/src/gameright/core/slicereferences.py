"""gameright slice references: task-scoped visual reference grant.

Generalized from the demo's `slice.py references`: export, grant, status,
revoke. Reference roots are configured per project (`design/references.json`,
`roots`), defaulting to `assets/`, `design/refs/` and `_logs/references/`.
A grant names exact image files for one task, lasts two hours, pins file
contents by hash, and is recorded in the ignored `_logs/reference-access.json`.
It changes no host permission and allows no shell image reader.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path

from .found import Found, _fail, _pass, _root

GRANT = Path("_logs") / "reference-access.json"
CONFIG = Path("design") / "references.json"
DEFAULT_ROOTS = ["assets", "design/refs", "_logs/references"]
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
TTL = 7200


def _roots(root: Path) -> list[str]:
    path = root / CONFIG
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            roots = data.get("roots") if isinstance(data, dict) else None
            if isinstance(roots, list) and roots:
                return [str(r).strip("/") for r in roots]
        except (OSError, ValueError):
            pass
    return list(DEFAULT_ROOTS)


def _check_image(root: Path, task: str, rel: str) -> str:
    rel = rel.replace("\\", "/").strip()
    if not rel or any(c in rel for c in "*?[") or rel.startswith("/") or ".." in Path(rel).parts:
        raise ValueError(f"not an exact image path: {rel}")
    if any(part.startswith(".") for part in Path(rel).parts):
        raise ValueError(f"hidden paths are not reference images: {rel}")
    if not rel.lower().endswith(IMAGE_EXT):
        raise ValueError(f"not an image: {rel}")
    roots = _roots(root) + [f"design/refs/{task}", f"_logs/references/{task}"]
    if not any(rel == r or rel.startswith(r + "/") for r in roots):
        raise ValueError(f"outside the reference roots ({', '.join(roots)}): {rel}")
    path = root / rel
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"reference image not found: {rel}")
    return rel


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _active(root: Path) -> dict:
    path = root / GRANT
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or time.time() > float(data.get("expires", 0)):
        return {}
    for rel, digest in (data.get("files") or {}).items():
        p = root / rel
        if not p.is_file() or _digest(p) != digest:
            return {}
    return data


def references(root: Path, action: str, task: str, reason: str, paths: list[str], manifest: str,
               sources: list[str], out: str, dry: bool) -> Found:
    try:
        if action == "status":
            data = _active(root)
            if data:
                return _pass([f"active visual reference grant: task={data.get('task')} files={len(data.get('files') or {})}; reason={data.get('reason')}"], grant="active")
            return _pass(["no active visual reference grant"], grant="none")
        if action == "revoke":
            if not dry:
                (root / GRANT).unlink(missing_ok=True)
            return _pass(["visual reference grant removed"], grant="none")
        if not task:
            return _fail([f"slice references {action}: pass --task ID."], error="no-task")
        if action == "export":
            dest = root / (out or f"_logs/references/{task}/export")
            if dest.exists():
                return _fail([f"slice references export: output folder must be new: {dest}"], error="out-exists")
            images = []
            for src in sources:
                s = root / src
                files = sorted(p for p in s.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXT) if s.is_dir() else [s]
                for f in files:
                    rel = _check_image(root, task, f.relative_to(root).as_posix())
                    images.append({"path": rel, "sha256": _digest(root / rel)})
            if not images:
                return _fail(["slice references export: name at least one --source image or folder."], error="no-source")
            if not dry:
                dest.mkdir(parents=True)
                for row in images:
                    shutil.copy2(root / row["path"], dest / Path(row["path"]).name)
                (dest / "manifest.json").write_text(json.dumps({"task": task, "images": images}, indent=2) + "\n", encoding="utf-8")
            return _pass([f"reference export: {len(images)} image(s) copied unchanged; manifest in {dest.relative_to(root).as_posix()}/manifest.json"], images=len(images))
        if action == "grant":
            if not reason.strip():
                return _fail(["slice references grant: pass --reason saying why direct reference access is needed."], error="no-reason")
            chosen = list(paths)
            if manifest:
                m = json.loads((root / manifest).read_text(encoding="utf-8-sig"))
                if m.get("task") != task:
                    raise ValueError("manifest task mismatch")
                for row in m.get("images", []):
                    if _digest(root / row["path"]) != row["sha256"]:
                        raise ValueError("export changed since its manifest was written")
                    chosen.append(row["path"])
            if not chosen:
                return _fail(["slice references grant: pass --path IMAGE (repeatable) or --manifest FILE."], error="no-path")
            files = {rel: _digest(root / rel) for rel in (_check_image(root, task, p) for p in chosen)}
            record = {"task": task, "reason": reason.strip(), "files": files, "expires": time.time() + TTL}
            if not dry:
                (root / GRANT).parent.mkdir(parents=True, exist_ok=True)
                (root / GRANT).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            return _pass([f"visual reference grant: task={task} files={len(files)} expires_in={TTL}s; direct reads only; reason={reason.strip()}"], grant="active", files=len(files))
        return _fail(["slice references: choose export, grant, status or revoke."], error="no-action")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return _fail([f"slice references: {exc}"], error="refused")


def slice_references(ctx) -> tuple[str, dict]:
    a = ctx.args
    found = references(
        _root(ctx),
        str(getattr(a, "action", "") or "status"),
        str(getattr(a, "task", "") or ""),
        str(getattr(a, "reason", "") or ""),
        [str(p) for p in (getattr(a, "path", None) or [])],
        str(getattr(a, "manifest", "") or ""),
        [str(p) for p in (getattr(a, "source", None) or [])],
        str(getattr(a, "out", "") or ""),
        bool(getattr(a, "dry_run", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
