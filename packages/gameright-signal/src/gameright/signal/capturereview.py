"""``gameright signal capture-review``: the signaling
page's standing review capture — one command that
photographs the page's named views, in one run, as one
stamped set.

The gap (issue #1238): the page's review captures were
produced by headless-browser code hand-written by each
seat per occasion — one-off scripts in /tmp and inline
command bodies, discarded after the run — though a
capture is a fully determined operation. The Author's
question stands on the issue's face: "are you doing
that thing where you're capturing the site for review
manually instead of programmatically?"

The joints the issue left open, decided here:

- **Prior art.** ``gameright media capture-review-media``
  (the showcase framing's build review set) already
  carries the set discipline, adopted whole: one folder
  per set under the review folder, staging into a
  sibling ``.part`` folder swapped in only when
  complete (a failed run leaves the last good set
  untouched), every capture stamped in its PNG text
  metadata, a ``manifest.json`` naming what the set
  holds, a sha stamp verified against the tree that
  bears it, and a plain-words refusal when no browser
  can be driven. What that command cannot do is this
  page: it photographs a build tree's pages full-page
  at fixed widths with no hand on the page, and this
  page's review set is a set of *states* at one target.
- **The flaky step.** The generic engine waits on
  network idle inside a settle budget; this page's
  feed never idles, and the audit harness's capture
  step timed out on it three times in one run (the
  signaling plan's §6 record). This command stands as
  the route for the page's review sets: its engine
  waits on the page's own standing signals — the
  scene's first node or the empty marker, the depth
  class, the panel's states — never on network idle,
  so the step that timed out is not in its path.
- **The target.** The Author's screen target, 720x1600
  device px: viewport 360x800 CSS px at DPR 2.
  ``--target`` names another device size and ``--dpr``
  another ratio; the device size must divide by the
  ratio exactly, so a capture's pixels are the
  target's, not a rounding of them.
- **The set.** In order: the scene at its three
  standing depths (``scene-depth3/2/1``), the scene
  with a worker's flyout open (``worker-flyout``), the
  panel standing (``panel-standing``), every census
  trigger's card in the panel's triggers section, in
  census order (``trigger-NN-<slug>``), and the panel
  with a monitor expanded (``panel-expanded``). The
  page loads stilled (its standing form), so a run's
  frames are the page's states, not its motion.
- **The page.** The published page by default;
  ``--url`` names another; ``--root`` serves a local
  tree's ``site/`` over a loopback port and captures
  its signaling page — against the same live feed the
  page itself reads, the feed being the journal's, not
  the tree's. Sets land in the desk's standing capture
  folder (``~/workspace/gameright-chat``) unless
  ``--out`` names another.
- **The engine.** Headless Chromium through Playwright
  — an optional extra of this package (``capture``),
  declared in its deps.toml; without it, or without
  Pillow (the stamp), the command refuses in plain
  words and every other signal command is unaffected.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from gameright.core.found import Found, _git

PUBLISHED_URL = "https://viraxvespa.github.io/GameRight/signaling/"
TARGET = (720, 1600)
DPR = 2
_HEX = frozenset("0123456789abcdef")
_FOLDER = re.compile(r"[^A-Za-z0-9._-]+")
_SLUG = re.compile(r"[^a-z0-9]+")
SETTLE_MS = 700

INSTALL = (
    "Install the capture extra into the Python running "
    "gameright: `python3 -m pip install "
    "\"gameright-signal[capture]\"`, then fetch its "
    "Chromium: `python3 -m playwright install chromium`."
)


def _fail(text: str) -> Found:
    """A plain-words refusal."""
    return Found(lines=[text], status="FAIL",
                 fields={"problems": 1, "found": 0})


def _folder_name(name: str) -> str:
    """A set's folder name: the name itself, with
    non-folder characters folded to dashes; "" if
    unusable."""
    folded = _FOLDER.sub("-", name.strip()).strip("-.")
    return "" if folded in (".", "..") else folded


def slugify(name: str) -> str:
    """A trigger card's filing slug: its name lowered,
    runs of non-alphanumerics folded to one dash."""
    return _SLUG.sub("-", name.lower()).strip("-")


def parse_target(spec: str) -> tuple[int, int] | None:
    """A ``--target`` spec ("720x1600") -> (w, h);
    None for a spec naming no size."""
    match = re.fullmatch(r"(\d+)x(\d+)", (spec or "").strip())
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def _tree_head(root: Path) -> str:
    """A tree's HEAD sha, or "" when the tree is not a
    git checkout with a resolvable HEAD."""
    code, out, _err = _git(root, "rev-parse", "HEAD", timeout=30)
    sha = out.strip().lower()
    if code == 0 and len(sha) >= 40 and all(c in _HEX for c in sha):
        return sha
    return ""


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


def _engine_ready() -> str:
    """The first missing engine piece's refusal text,
    or "" when the engine can run."""
    try:
        import playwright  # noqa: F401
    except ImportError:
        return ("playwright is not installed, so no "
                "browser can be driven and no page can "
                f"be captured. {INSTALL}")
    try:
        import PIL  # noqa: F401
    except ImportError:
        return ("Pillow is not installed, so a capture "
                "cannot carry its stamp. " + INSTALL)
    return ""


class ShootError(Exception):
    """The engine cannot capture: the caller's refusal
    text."""


def shoot(url: str, serve_root: Path | None, staging: Path,
          css: tuple[int, int], dsf: int,
          settle_ms: int) -> list[dict]:
    """Drive the page through its named views, capturing
    each into ``staging``. Returns the capture rows
    ({view, file, bytes, note}) in the set's order.
    Raises ShootError, naming the state the page stood
    in, when a view cannot be taken."""
    from playwright.sync_api import sync_playwright

    server = None
    if serve_root is not None:
        import threading
        from functools import partial
        from http.server import (SimpleHTTPRequestHandler,
                                 ThreadingHTTPServer)

        class _Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            partial(_Quiet, directory=str(serve_root)))
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever,
                         daemon=True).start()
        url = f"http://127.0.0.1:{port}/signaling/"
    rows: list[dict] = []

    def take(page, view: str) -> None:
        dest = staging / f"{view}.png"
        page.screenshot(path=str(dest))
        rows.append({"view": view, "file": dest.name,
                     "bytes": dest.stat().st_size, "note": ""})

    try:
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(
                    args=["--no-sandbox"])
            except Exception as exc:
                raise ShootError(
                    "playwright is installed but its "
                    f"Chromium cannot launch "
                    f"({exc.__class__.__name__}: {exc}). "
                    f"{INSTALL}") from exc
            try:
                context = browser.new_context(
                    viewport={"width": css[0], "height": css[1]},
                    device_scale_factor=dsf)
                page = context.new_page()
                try:
                    page.goto(url, wait_until="load",
                              timeout=60000)
                    page.wait_for_function(
                        "document.querySelectorAll("
                        "'#tree [data-node]').length > 0 || "
                        "!document.getElementById('empty')"
                        ".hidden", timeout=30000)
                except Exception as exc:
                    raise ShootError(
                        "the page stood without its scene "
                        f"at {url} — no node and no empty "
                        "marker inside 30 s, so there is "
                        "no standing page to capture "
                        f"({exc.__class__.__name__}).") from exc
                page.wait_for_timeout(settle_ms)

                def set_depth(n: int) -> None:
                    page.click("#settingsbtn")
                    page.wait_for_function(
                        "!document.getElementById("
                        "'settingspanel').hidden",
                        timeout=5000)
                    page.click(
                        f'#settingspanel [data-depth="{n}"]')
                    page.wait_for_function(
                        "document.getElementById('main')"
                        f".className.includes('depth-{n}')",
                        timeout=5000)
                    page.click("#settingsbtn")
                    page.wait_for_timeout(settle_ms)

                page.wait_for_function(
                    "document.getElementById('main')"
                    ".className.includes('depth-3')",
                    timeout=5000)
                take(page, "scene-depth3")
                set_depth(2)
                take(page, "scene-depth2")
                set_depth(1)
                take(page, "scene-depth1")
                set_depth(3)

                worker = page.query_selector(
                    '#tree [data-node^="worker:"]')
                if worker is None:
                    raise ShootError(
                        "no worker stands in the scene, so "
                        "the flyout view cannot be taken: "
                        "the set is a review of a standing "
                        "house, and this run's scene holds "
                        "no worker.")
                page.evaluate(
                    "el => el.dispatchEvent(new MouseEvent("
                    "'click', {bubbles: true}))", worker)
                page.wait_for_function(
                    "!document.getElementById('nodepanel')"
                    ".hidden", timeout=5000)
                page.wait_for_timeout(300)
                take(page, "worker-flyout")
                page.keyboard.press("Escape")
                page.wait_for_function(
                    "document.getElementById('nodepanel')"
                    ".hidden", timeout=5000)

                page.click('.mcell[data-monitor="desks"]')
                page.wait_for_function(
                    "!document.getElementById("
                    "'monitorpanel').hidden", timeout=5000)
                page.wait_for_timeout(settle_ms)
                take(page, "panel-standing")

                names = page.evaluate(
                    "[...document.querySelectorAll("
                    "'#triggerslot .trigger')].map(s => "
                    "s.querySelector('.tname').textContent)")
                if not names:
                    raise ShootError(
                        "the panel's triggers section holds "
                        "no card, so the trigger views "
                        "cannot be taken — the census view "
                        "the set exists to read is absent "
                        "from the page.")
                cards = page.locator("#triggerslot .trigger")
                for i, name in enumerate(names):
                    page.evaluate(
                        "i => { const c = document."
                        "querySelectorAll('#triggerslot "
                        ".trigger')[i]; const sc = document."
                        "querySelector('.panelscroll'); "
                        "sc.scrollTop += c."
                        "getBoundingClientRect().top - sc."
                        "getBoundingClientRect().top - 8; }",
                        i)
                    page.wait_for_timeout(200)
                    view = (f"trigger-{i + 1:02d}-"
                            f"{slugify(name)}")
                    dest = staging / f"{view}.png"
                    cards.nth(i).screenshot(path=str(dest))
                    rows.append({
                        "view": view, "file": dest.name,
                        "bytes": dest.stat().st_size,
                        "note": f"trigger card: {name}"})

                page.click('.monitor[data-monitor="workers"]')
                page.wait_for_function(
                    "document.getElementById("
                    "'monitorpanel').classList.contains("
                    "'expanded')", timeout=5000)
                page.wait_for_timeout(settle_ms)
                take(page, "panel-expanded")
                context.close()
            finally:
                browser.close()
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
    return rows


def build_signal_capture_review(
    set_name: str, build: str, url: str, root: Path | None,
    out: Path | None, target: tuple[int, int], dpr: int,
    settle_ms: int, *, shoot_fn=None,
) -> Found:
    """Capture the signaling page's named views as the
    ``set_name`` set of the ``build`` head."""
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
                     f"does not divide by the DPR {dpr}: a "
                     "capture's pixels must be the "
                     "target's, not a rounding of them. "
                     "Nothing was captured.")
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
        if not (serve_root / "signaling" / "index.html").is_file():
            return _fail("no signaling page stands under "
                         f"{serve_root} (signaling/"
                         "index.html): there is nothing "
                         "to capture. Nothing was captured.")
        sha = _tree_head(root)
        named = build.lower()
        is_sha = len(named) >= 4 and all(c in _HEX
                                         for c in named)
        if sha and is_sha and not sha.startswith(named):
            return _fail(
                f"The build tree stands at {sha}, not "
                f"{build}: captures are stamped with the "
                "head they are taken from, and this tree "
                "does not bear that stamp. Nothing was "
                "captured.")
        page_source = f"tree {root}"
    head_source = ("tree" if sha else "caller")
    engine = shoot_fn if shoot_fn is not None else shoot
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
        rows = engine(url, serve_root, staging, css, dpr,
                      settle_ms)
        for row in rows:
            _stamp(staging / row["file"], {
                "BuildHead": build, "View": row["view"],
                "Page": page_source,
                "Target": f"{target[0]}x{target[1]} device "
                          f"px at DPR {dpr}"})
            row["bytes"] = (staging / row["file"]).stat().st_size
        manifest = {
            "tool": "gameright signal capture-review",
            "set": set_name, "build": build,
            "tree_head": sha, "head_source": head_source,
            "page": page_source,
            "captured_at": datetime.now(
                timezone.utc).isoformat(),
            "target": {"device_px": list(target),
                       "viewport_css_px": list(css),
                       "dpr": dpr},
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
        f"capture-review: {len(rows)} view(s) of "
        f"{page_source} as set {set_name} of build "
        f"{build} at {target[0]}x{target[1]} device px"]
    for row in rows:
        lines.append(f"{row['view']} -> {row['file']} "
                     f"({row['bytes']} bytes)")
    lines.append(f"manifest: {dest_dir / 'manifest.json'}")
    return Found(
        lines=lines, status="PASS",
        fields={"set": set_name, "build": build,
                "tree_head": sha, "head_source": head_source,
                "page": page_source, "out": str(dest_dir),
                "captures": rows, "count": len(rows),
                "problems": 0, "found": len(rows)})


def capture_review(ctx) -> tuple[str, dict]:
    given_out = str(getattr(ctx.args, "out", "") or "")
    given_root = str(getattr(ctx.args, "root", "") or "")
    target = parse_target(
        str(getattr(ctx.args, "target", "") or "")) or TARGET
    found = build_signal_capture_review(
        str(getattr(ctx.args, "set", "") or ""),
        str(getattr(ctx.args, "build", "") or ""),
        str(getattr(ctx.args, "url", "") or "")
        or PUBLISHED_URL,
        Path(given_root) if given_root else None,
        Path(given_out) if given_out else None,
        target,
        int(getattr(ctx.args, "dpr", 0) or DPR),
        int(getattr(ctx.args, "wait", SETTLE_MS) or 0))
    ctx.out.extend(found.lines)
    return found.status, found.fields
