from __future__ import annotations
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from gameright.core.found import Found, _git
from .. import captureshoot
from .target import DPR, PUBLISHED_URL, SETTLE_MS, ShootError, TARGET, _HEX, _fail, _folder_name, _tree_head, parse_target


def build_signal_capture_review(
    set_name: str, build: str, url: str, root: Path | None,
    out: Path | None, target: tuple[int, int], dpr: int,
    settle_ms: int, *, shoot_fn=None,
) -> Found:
    """Capture the page's views as a set"""
    set_name = (set_name or "").strip()
    build = (build or "").strip()
    if not set_name:
        return _fail("capture-review names no set: pass "
                     "--set <name>. Nothing was captured.")
    folder = _folder_name(set_name)
    if not folder:
        return _fail(f"--set {set_name!r} names no usable "
                     "set folder. Nothing was captured.")
    if not build:
        return _fail("capture-review names no build head: "
                     "pass --build <head>. Nothing was "
                     "captured.")
    if target[0] % dpr or target[1] % dpr:
        return _fail(f"the target {target[0]}x{target[1]} "
                     f"does not divide by the DPR {dpr}: "
                     "a capture's pixels must be the "
                     "target's, not a rounding. Nothing "
                     "was captured.")
    css = (target[0] // dpr, target[1] // dpr)
    serve_root: Path | None = None
    page_source = url
    sha = ""
    if root is not None:
        if not root.is_dir():
            return _fail(f"Build tree not found: {root}. "
                         "Nothing was captured.")
        site = root / "site"
        serve_root = site if site.is_dir() else root
        page_file = serve_root / "signaling" / "index.html"
        if not page_file.is_file():
            return _fail("no signaling page stands under "
                         f"{serve_root}: nothing to "
                         "capture. Nothing was captured.")
        sha = _tree_head(root)
        named = build.lower()
        is_sha = len(named) >= 4 and all(c in _HEX
                                         for c in named)
        if sha and is_sha and not sha.startswith(named):
            return _fail(
                f"The build tree stands at {sha}, not "
                f"{build}: captures are stamped with the "
                "head they are taken from. Nothing was "
                "captured.")
        page_source = f"tree {root}"
    head_source = "tree" if sha else "caller"
    engine = shoot_fn if shoot_fn is not None else captureshoot.shoot
    if shoot_fn is None:
        # The engine check is read off the package at
        # call time (capturereview._engine_ready, the
        # name the package re-exports), so a stub
        # standing on the package is the check the
        # build runs — a stub the build cannot see is
        # a test that tests nothing (found at
        # GR #3214's course: the check stood imported
        # into this module's own namespace, and the
        # suite's stub of the package name never
        # reached it, so the refusal test captured the
        # live page and passed the build instead).
        import sys

        missing = sys.modules[__package__]._engine_ready()
        if missing:
            return _fail(missing)
    out_root = out if out is not None else (
        Path.home() / "workspace" / "gameright-chat")
    staging = out_root / f".{folder}.part"
    dest_dir = out_root / folder
    try:
        staging.mkdir(parents=True, exist_ok=True)
        shot = engine(url, serve_root, staging, css, dpr,
                      settle_ms)
        rows = shot["rows"]
        for row in rows:
            _stamp(staging / row["file"], {
                "BuildHead": build, "View": row["view"],
                "Page": page_source,
                "Target": f"{target[0]}x{target[1]} device "
                          f"px at DPR {dpr}"})
            row["bytes"] = (staging / row["file"]).stat().st_size
        manifest = {
            "tool": "gameright signal capture-review",
            "set": set_name, "build": build, "tree_head": sha,
            "head_source": head_source, "page": page_source,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "served_at": shot.get("served_at"),
            "target": {"device_px": list(target),
                       "viewport_css_px": list(css), "dpr": dpr},
            "captures": rows}
        (staging / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n",
            encoding="utf-8")
    except (ShootError, OSError) as exc:
        shutil.rmtree(staging, ignore_errors=True)
        return _fail(f"{str(exc).rstrip('.')}. Nothing was "
                     "captured; any earlier set stands "
                     "untouched.")
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    os.replace(staging, dest_dir)
    lines = [
        f"capture-review: {len(rows)} view(s) of {page_source} "
        f"as set {set_name} of build {build} at "
        f"{target[0]}x{target[1]} device px"]
    for row in rows:
        lines.append(f"{row['view']} -> {row['file']} "
                     f"({row['bytes']} bytes)")
    lines.append(f"manifest: {dest_dir / 'manifest.json'}")
    return Found(
        lines=lines, status="PASS",
        fields={"set": set_name, "build": build, "tree_head": sha,
                "head_source": head_source, "page": page_source,
                "out": str(dest_dir), "captures": rows,
                "count": len(rows), "problems": 0,
                "found": len(rows)})


def capture_review(ctx) -> tuple[str, dict]:
    args = ctx.args
    given_out = str(getattr(args, "out", "") or "")
    given_root = str(getattr(args, "root", "") or "")
    target = parse_target(
        str(getattr(args, "target", "") or "")) or TARGET
    found = build_signal_capture_review(
        str(getattr(args, "set", "") or ""),
        str(getattr(args, "build", "") or ""),
        str(getattr(args, "url", "") or "") or PUBLISHED_URL,
        Path(given_root) if given_root else None,
        Path(given_out) if given_out else None,
        target,
        int(getattr(args, "dpr", 0) or DPR),
        int(getattr(args, "wait", SETTLE_MS) or 0))
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _stamp(path: Path, texts: dict[str, str]) -> None:
    """Write the stamp into a capture's PNG text
    metadata."""
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo

    info = PngInfo()
    for key, value in texts.items():
        info.add_text(key, value)
    with Image.open(path) as image:
        image.save(path, pnginfo=info)
