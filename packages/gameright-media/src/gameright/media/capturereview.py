"""``gameright media capture-review-media``: the standing
visual-review capture — a build's pages photographed at both
widths, per build head, into the review folder.

The gap (issue #641): no tool captured a build's pages at
both widths, per build state, into the review folder; the
capture was manual desk labour re-discharged each session.
The tool is artefact-generic — any build whose pages go
up for visual review — with the theoviralogy build's
media-by-lot step as its first consumer.

The joints the issue left open, decided here:

- **Widths.** "Both widths" is the house's witness pair —
  wide 1440x900, narrow 390x844, the closing witness
  walks' widths; ``--widths`` also takes either alone.
  Captures are full-page: a page's state, whole, is what
  a review files.
- **The head stamp.** ``--build`` names the head (or state)
  the captures are of: it names the set's folder under
  ``--out``, is written into every PNG's text metadata, and
  stands in the set's manifest. When the build tree is a
  git checkout, a head given as a sha must match the tree's
  HEAD — captures never carry a stamp the tree does not
  bear. A non-sha name is caller-declared, and the manifest
  says so (``head_source``) beside the tree's HEAD.
- **The set.** One folder per head: ``<out>/<build>/``
  holds ``<page>--<width>.png`` per page and width plus
  ``manifest.json``. A run stages into a sibling ``.part``
  folder and swaps it in only when complete, so a re-run
  gives a fresh, complete set; a failed run leaves the
  last good set untouched.
- **Pages.** Every ``.html`` / ``.htm`` file under the
  build tree, the lookup walk's pruned folders aside. The
  engine (``captureshoot``) serves the tree over a local
  HTTP port and drives headless Chromium through
  Playwright — a declared, not-required dep; without it
  the command refuses in plain words.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from gameright.core.found import PRUNE_DIRS, Found, _git, _rel, _root

from . import captureshoot

WIDE = (1440, 900)
NARROW = (390, 844)
_WIDTHS = (("wide", WIDE), ("narrow", NARROW))
_HEX = frozenset("0123456789abcdef")
_FOLDER = re.compile(r"[^A-Za-z0-9._-]+")


def _fail(text: str) -> Found:
    """A plain-words refusal."""
    return Found(lines=[text], status="FAIL",
                 fields={"problems": 1, "found": 0})


def selected_widths(spec: str) -> list[tuple[str, tuple[int, int]]] | None:
    """A ``--widths`` spec -> [(name, (w, h))], wide first;
    None for a spec naming no width set."""
    spec = (spec or "").strip().lower()
    if spec == "both":
        return list(_WIDTHS)
    for name, size in _WIDTHS:
        if spec == name:
            return [(name, size)]
    return None


def find_pages(root: Path) -> list[Path]:
    """Every page under the build tree, sorted by relative
    path; pruned folders are never entered."""
    pages: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if d not in PRUNE_DIRS)
        for name in sorted(filenames):
            if name.lower().endswith((".html", ".htm")):
                pages.append(Path(dirpath) / name)
    return sorted(pages, key=lambda p: _rel(root, p))


def page_slug(root: Path, page: Path) -> str:
    """A page's filing name: its root-relative path without
    the extension, folders joined by ``__`` (graph/index.html
    -> graph__index; index.html -> index)."""
    rel = _rel(root, page)
    stem = rel.rsplit(".", 1)[0]
    return "__".join(Path(stem).parts)


def tree_head(root: Path) -> str:
    """The build tree's HEAD sha, or \"\" when the tree is
    not a git checkout with a resolvable HEAD."""
    code, out, _err = _git(root, "rev-parse", "HEAD", timeout=30)
    sha = out.strip().lower()
    if code == 0 and len(sha) >= 40 and all(c in _HEX for c in sha):
        return sha
    return ""


def _folder_name(build: str) -> str:
    """The set folder's name for a head: the head itself, with
    non-folder characters folded to dashes; \"\" if unusable."""
    name = _FOLDER.sub("-", build.strip()).strip("-.")
    return "" if name in (".", "..") else name


def _stamp(path: Path, texts: dict[str, str]) -> None:
    """Write the stamp into a capture's PNG text metadata."""
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo

    info = PngInfo()
    for key, value in texts.items():
        info.add_text(key, value)
    with Image.open(path) as image:
        image.save(path, pnginfo=info)


def build_capture_review_media(
    root: Path, build: str, widths_spec: str, out: Path | None,
    wait_ms: int, *, shoot=None,
) -> Found:
    """Capture ``root``'s pages at the named widths into
    ``out`` as the set of the ``build`` head."""
    build = (build or "").strip()
    if not root.is_dir():
        return _fail(f"Build tree not found: {root}. Nothing "
                     "was captured.")
    if not build:
        return _fail("capture-review-media names no build "
                     "head: pass --build <head>. Nothing was "
                     "captured.")
    folder = _folder_name(build)
    if not folder:
        return _fail(f"--build {build!r} names no usable set "
                     "folder. Nothing was captured.")
    widths = selected_widths(widths_spec)
    if widths is None:
        return _fail(f"--widths {widths_spec!r} names no "
                     "width set: use both, wide or narrow. "
                     "Nothing was captured.")
    sha = tree_head(root)
    named = build.lower()
    is_sha = len(named) >= 4 and all(c in _HEX for c in named)
    if sha and is_sha and not sha.startswith(named):
        return _fail(
            f"The build tree stands at {sha}, not {build}: "
            "captures are stamped with the head they are "
            "taken from, and this tree does not bear that "
            "stamp. Nothing was captured.")
    head_source = "tree" if sha and is_sha else "caller"
    pages = find_pages(root)
    if not pages:
        return _fail(f"No pages (.html files) stand under "
                     f"{root}: there is nothing to capture. "
                     "Nothing was captured.")
    engine = shoot if shoot is not None else captureshoot.shoot
    if shoot is None and not captureshoot.playwright_ready():
        return _fail(
            "playwright is not installed, so no browser can "
            "be driven and no page can be captured. "
            f"{captureshoot.INSTALL} Nothing was captured.")
    out_root = out if out is not None else (
        root / "_logs" / "capture-review-media")
    staging = out_root / f".{folder}.part"
    dest_dir = out_root / folder
    jobs: list[dict] = []
    for wname, (w, h) in widths:
        for page in pages:
            slug = page_slug(root, page)
            jobs.append({
                "page": _rel(root, page), "width": w, "height": h,
                "dest": staging / f"{slug}--{wname}.png",
                "key": f"{slug}|{wname}", "slug": slug,
                "wname": wname})
    try:
        staging.mkdir(parents=True, exist_ok=True)
        notes = engine(root, jobs, wait_ms)
        rows: list[dict] = []
        for job in jobs:
            _stamp(job["dest"], {
                "BuildHead": build, "Page": job["page"],
                "Width": f"{job['wname']} {job['width']}x"
                         f"{job['height']}"})
            rows.append({
                "page": job["page"], "width": job["wname"],
                "viewport": [job["width"], job["height"]],
                "file": job["dest"].name,
                "bytes": job["dest"].stat().st_size,
                "settle": notes.get(job["key"], "") or "settled"})
        manifest = {
            "tool": "gameright media capture-review-media",
            "build": build, "tree_head": sha,
            "head_source": head_source, "root": str(root),
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "widths": {name: list(size) for name, size in widths},
            "captures": rows}
        (staging / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    except (captureshoot.ShootError, OSError) as exc:
        shutil.rmtree(staging, ignore_errors=True)
        return _fail(f"{str(exc).rstrip('.')}. Nothing was "
                     "captured; any earlier set stands "
                     "untouched.")
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    os.replace(staging, dest_dir)
    source_line = (
        f"the tree stands at {sha}" if sha else
        "the build tree is not a git checkout")
    lines = [
        f"capture-review-media: {len(pages)} page(s) at "
        f"{len(widths)} width(s) of build {build} "
        f"({source_line})"]
    for row in rows:
        lines.append(
            f"{row['page']} [{row['width']} "
            f"{row['viewport'][0]}x{row['viewport'][1]}] -> "
            f"{_rel(root, dest_dir / row['file'])} "
            f"({row['bytes']} bytes, {row['settle']})")
    lines.append(f"manifest: {_rel(root, dest_dir / 'manifest.json')}")
    return Found(
        lines=lines, status="PASS",
        fields={"build": build, "tree_head": sha,
                "head_source": head_source,
                "out": _rel(root, dest_dir),
                "captures": rows, "count": len(rows),
                "problems": 0, "found": len(rows)})


def capture_review_media(ctx) -> tuple[str, dict]:
    given = str(getattr(ctx.args, "out", "") or "")
    found = build_capture_review_media(
        _root(ctx),
        str(getattr(ctx.args, "build", "") or ""),
        str(getattr(ctx.args, "widths", "both") or "both"),
        Path(given) if given else None,
        int(getattr(ctx.args, "wait", 1000) or 0))
    ctx.out.extend(found.lines)
    return found.status, found.fields
