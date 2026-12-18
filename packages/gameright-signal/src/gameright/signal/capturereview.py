"""``gameright signal capture-review``: the signaling
page's standing review capture — one command that
photographs the page's views as one set.

The gap (issue #1238): the page's review captures were
produced by headless-browser code hand-written by each
seat per occasion and discarded after the run, though
a capture is a determined operation. The
Author's question stands on the issue's face.

The joints the issue left open, decided here:

- **Prior art.** ``gameright media capture-review-media``
  (the showcase framing's build review set) already
  carries the set discipline, adopted whole: one folder
  per set, staged and swapped in only when complete,
  every capture stamped in its PNG metadata, a
  ``manifest.json``, a sha stamp verified against the
  tree that bears it. What it cannot do is this
  page: it photographs a build tree's pages full-page
  at fixed widths with no hand on the page, and this
  page's review set is a set of *states* at one target.
- **The flaky step.** The generic engine waits on
  network idle inside a settle budget; this page's
  feed never idles, and the audit harness's capture
  step timed out on it three times in one run (the
  signaling plan's §6 record). This command stands as
  the route for the page's review sets; its engine
  (``captureshoot``) fetches the page and its feed
  itself and waits on the page's own standing
  signals, never on network idle.
- **The target.** The Author's screen target, 720x1600
  device px: a 360x800 viewport at DPR 2.
  ``--target`` names another device size and ``--dpr``
  another ratio; the device size must divide by the
  ratio exactly, so a capture's pixels are the
  target's, not a rounding of them.
- **The set.** In order: the scene at its three
  standing depths (``scene-depth3/2/1``), a worker's
  flyout, the panel standing, every census trigger's
  card in census order (``trigger-NN-<slug>``), and
  the panel expanded. The page loads stilled, so a
  run's frames are its states, not its motion.
- **The page.** The published page by default;
  ``--url`` names another; ``--root`` serves a local
  tree's ``site/`` and captures its signaling page —
  against the same live feed the page itself reads.
  Sets land in ``~/workspace/gameright-chat`` unless
  ``--out`` names another.
- **The engine.** Headless Chromium through
  Playwright — an optional extra (``capture``),
  declared in its deps.toml; without it, or without
  Pillow (the stamp), the command refuses in plain
  words."""
from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from gameright.core.found import Found, _git

from . import captureshoot

PUBLISHED_URL = "https://viraxvespa.github.io/GameRight/signaling/"
TARGET = (720, 1600)
DPR = 2
_HEX = frozenset("0123456789abcdef")
_FOLDER = re.compile(r"[^A-Za-z0-9._-]+")
SETTLE_MS = 700
ShootError = captureshoot.ShootError
slugify = captureshoot.slugify


def _fail(text: str) -> Found:
    """A plain-words refusal."""
    return Found(lines=[text], status="FAIL",
                 fields={"problems": 1, "found": 0})


def _folder_name(name: str) -> str:
    """A set's folder name, non-folder characters
    folded to dashes; "" if unusable."""
    folded = _FOLDER.sub("-", name.strip()).strip("-.")
    return "" if folded in (".", "..") else folded


def parse_target(spec: str) -> tuple[int, int] | None:
    """A ``--target`` spec ("720x1600") -> (w, h)."""
    match = re.fullmatch(r"(\d+)x(\d+)", (spec or "").strip())
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def _tree_head(root: Path) -> str:
    """A tree's HEAD sha, or "" when it has none."""
    code, out, _err = _git(root, "rev-parse", "HEAD", timeout=30)
    sha = out.strip().lower()
    if code == 0 and len(sha) >= 40 and all(c in _HEX for c in sha):
        return sha
    return ""


def _engine_ready() -> str:
    """The first missing engine piece's refusal text,
    or "" when the engine can run."""
    if not captureshoot.playwright_ready():
        return ("playwright is not installed, so no "
                "browser can be driven and no page can "
                f"be captured. {captureshoot.INSTALL}")
    try:
        import PIL  # noqa: F401
    except ImportError:
        return ("Pillow is not installed, so a capture "
                "cannot carry its stamp. "
                + captureshoot.INSTALL)
    return ""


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
        missing = _engine_ready()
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
            "feed_served_at": shot.get("feed_served_at"),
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


