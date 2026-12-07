"""``gameright ship``: release exports and publishing, rebuilt from release.py.

The tools audit assigns the demo's release.py to the ship group minus
the week ritual: ``gameright ship`` = release's web export / Pages. What is
NOT ported, deliberately:

- week-start / week-pin / ci-archive — the Grok Build week system
  stays with the game repos (decision 16); this repo versions
  independently and has no weeks.
- archives — archives stay with the demo repo (decision 10); the new
  game has no archive system.
- release.py changelog — superseded by ``gameright doc changelog``.
- graphs — the demo's published code graphs (the game.html group
  map, the tools.html route map, and their data bundles) are
  game-specific, not portable tooling (Vira's ruling, 2026-12-07).
  Each game repo owns its own graph generation: the frozen demo
  keeps its existing pipeline, and the new game will build its own
  when it needs one. That ruling also settles the graphs' file-level
  pages (game-full.html, tools-full.html) and the tools health
  bundle — game-side concerns, not a deferred batch of this repo.

The batch, mirroring the demo's Pages pipeline (pages.yml):

    hash        the pages-hash: a stable hash of the game-affecting
                export inputs, so Pages can skip a Godot export
    mips        enable texture mipmaps on 3D world imports (the
                pre-export flip the export step depends on)
    export      the Web export itself: mips, import, export,
                postexport, with every tracked-file side effect
                restored afterwards (the demo's export-web, minus
                --archives)
    postexport  stamp a Web export: build id from the binary,
                cache-busted shell, notes script, streamed music
    notes       copy version/changelog JSON onto a Pages site as
                loose data files plus a notes.js payload

Writers take ``--root`` like the look group; a tree that lacks what a
command needs degrades to plain-words INFO with exit 0, except where
shipping the result would be a genuine defect (a postexport stamp
missing its streamed music, an export step that fails) — those are
FAIL, in plain words.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from gameright.core.found import Found, _clip, _missing_root, _rel, _root

# ---------------------------------------------------------------------------
# hash — the Pages skip hash (the demo's pages-hash)
# ---------------------------------------------------------------------------

# The exact input set and digest the demo's pages-hash uses, so a hash
# from this command means the same thing as the demo's: changing any of
# these files, or anything under scripts/, scenes/, or assets/, changes
# the export; the baked notes files never do.
HASH_FILES = (
    "export_presets.cfg",
    "project.godot",
    "tools/release.py",
    "tools/lib/boot.py",
    "tools/lib/release/web_postexport.py",
    "tools/data/web_shell.html",
    "tools/lib/release/enable_texture_mips.py",
    "tools/lib/release/export_web.py",
    "tools/lib/release/publish_notes_site.py",
)
HASH_DIRS = ("scripts", "scenes", "assets")
HASH_NOTES_SKIP = {"scripts/data/version.json", "scripts/data/changelog.json"}
HASH_SKIP_PARTS = {".git", "_logs", "site", "docs", "_pages", ".godot"}


def _hash_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for rel in HASH_FILES:
        path = root / rel
        if path.is_file():
            out.append(path)
    for folder in HASH_DIRS:
        base = root / folder
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if any(part in HASH_SKIP_PARTS for part in path.parts):
                continue
            if path.relative_to(root).as_posix() in HASH_NOTES_SKIP:
                continue
            out.append(path)
    out.sort(key=lambda p: p.relative_to(root).as_posix())
    return out


def game_hash(root: Path) -> tuple[str, int]:
    """(sha256 hexdigest, file count) over the game-affecting inputs."""
    digest = hashlib.sha256()
    files = _hash_files(root)
    for path in files:
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest(), len(files)


def build_hash(root: Path, out_file: Path | None) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the game hash")
    digest, count = game_hash(root)
    lines = [f"game_hash={digest} files={count}"]
    if count == 0:
        lines.append(
            "No game-affecting inputs found: this tree has none of "
            "export_presets.cfg, project.godot, scripts/, scenes/, assets/."
        )
        return Found(lines=lines, fields={"game_hash": digest, "files": 0, "found": 0})
    if out_file is not None:
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(digest + "\n", encoding="utf-8")
        lines.append(f"hash written to {out_file}")
    lines.append(
        "Pages compares this hash with the cached export's: equal means "
        "the export on the site is still the build of this tree."
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={"game_hash": digest, "files": count, "found": 1},
    )


def hash_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    out_arg = getattr(ctx.args, "out", None)
    out_file = Path(str(out_arg)).expanduser() if out_arg else None
    found = build_hash(root, out_file)
    ctx.out.extend(found.lines)
    return found.status, found.fields


# ---------------------------------------------------------------------------
# mips — enable texture mipmaps (the demo's mips)
# ---------------------------------------------------------------------------

MIP_DIRS = ("sprites", "tiles", "props", "fx")  # under assets/
MIP_FLAG = "mipmaps/generate"
MIP_ON = "mipmaps/generate=true"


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


def _mip_imports(root: Path) -> list[Path]:
    found: list[Path] = []
    for name in MIP_DIRS:
        folder = root / "assets" / name
        if folder.is_dir():
            found.extend(sorted(folder.rglob("*.import")))
    return found


def apply_mips(root: Path, write: bool) -> tuple[dict[str, int], list[tuple[str, str]]]:
    """(counts by action, [(action, repo-relative path)] for changes)."""
    counts = {"on": 0, "insert": 0, "already": 0, "skip": 0}
    changed: list[tuple[str, str]] = []
    for path in _mip_imports(root):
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
    paths = _mip_imports(root)
    if not paths:
        return Found(
            lines=[
                f"No .import files under the 3D asset folders in {root} "
                "(assets/sprites, assets/tiles, assets/props, assets/fx).",
                "There is nothing to flip; UI imports are left alone by design.",
            ],
            fields={"files": 0, "found": 0},
        )
    counts, changed = apply_mips(root, write=not check_only)
    lines = [f"{action}\t{rel}" for action, rel in changed]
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
        },
    )


def mips_command(ctx) -> tuple[str, dict]:
    found = build_mips(_root(ctx), bool(getattr(ctx.args, "check", False)))
    ctx.out.extend(found.lines)
    return found.status, found.fields


# ---------------------------------------------------------------------------
# postexport — stamp a Web export (the demo's postexport)
# ---------------------------------------------------------------------------

NOTES_SCRIPT = '<script src="data/notes.js"></script>'
DATA_FETCH = (
    "self.addEventListener('fetch',event=>{"
    "const u=event.request.url;"
    "if(u.includes('/data/')){"
    "event.respondWith(fetch(event.request).catch(()=>caches.match(event.request)));"
    "}});\n"
)
# Music the browser streams itself; export_presets.cfg keeps it out of
# the pck, so the stamp copies it next to the export.
DEFAULT_MUSIC = ("assets/audio/music_dungeon.mp3", "assets/audio/music_hub.wav")


def _version_label(root: Path) -> str:
    path = root / "scripts" / "data" / "version.json"
    if not path.is_file():
        return "dev"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "dev"
    label = str(data.get("label") or "").strip() if isinstance(data, dict) else ""
    return label if label else "dev"


def _binary_id(out_dir: Path, root: Path) -> str:
    """Cache id from the export binary (the demo's rule: id follows the
    binary, not the notes label); falls back to the version label."""
    digest = hashlib.sha256()
    found = False
    for name in ("index.pck", "index.wasm", "index.js"):
        path = out_dir / name
        if path.is_file():
            digest.update(name.encode("utf-8"))
            digest.update(path.read_bytes())
            found = True
    if found:
        return digest.hexdigest()[:16]
    return _version_label(root)


def _ensure_notes_script(text: str) -> str:
    if "data/notes.js" in text:
        return text
    if "</head>" in text:
        return text.replace("</head>", NOTES_SCRIPT + "</head>", 1)
    return NOTES_SCRIPT + text


def _patch_export_html(text: str, build_id: str) -> str:
    q = "?v=%s" % build_id

    def add_q(url: str) -> str:
        if "?" in url or url.startswith("data/"):
            return url
        return url + q

    text = re.sub(
        r'(src=")(index\.js)(")',
        lambda m: m.group(1) + add_q(m.group(2)) + m.group(3),
        text,
        count=1,
    )
    text = re.sub(
        r'(href=")(index\.(?:manifest\.json|icon\.png|apple-touch-icon\.png|png))(")',
        lambda m: m.group(1) + add_q(m.group(2)) + m.group(3),
        text,
    )
    text = re.sub(
        r'(\"serviceWorker\"\s*:\s*\")(index\.service\.worker\.js)(\")',
        lambda m: m.group(1) + add_q(m.group(2)) + m.group(3),
        text,
        count=1,
    )
    assign = "window.__wdbBuildId=%s;" % json.dumps(build_id)
    text, n = re.subn(
        r"window\.__wdbBuildId\s*=\s*(?:\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')\s*;",
        assign,
        text,
        count=1,
    )
    if not n:
        hook = "<script>" + assign + "</script>"
        if "</head>" in text:
            text = text.replace("</head>", hook + "</head>", 1)
        else:
            text = hook + text
    return _ensure_notes_script(text)


def _patch_service_worker(text: str, build_id: str) -> str:
    nxt = "WDB_%s" % build_id
    patched, n = re.subn(
        r"(const\s+CACHE_NAME\s*=\s*['\"])([^'\"]+)(['\"])",
        r"\g<1>%s\g<3>" % nxt,
        text,
        count=1,
    )
    if not n:
        patched, n = re.subn(
            r"(['\"])GODOT[^'\"]*(['\"])",
            r"\g<1>%s\g<2>" % nxt,
            text,
            count=1,
        )
        if n:
            text = patched
    else:
        text = patched
    if "/data/" not in text:
        text = DATA_FETCH + text
    return text


def stamp_export(
    out_dir: Path,
    root: Path,
    *,
    notes_only: bool = False,
    music: tuple[str, ...] = DEFAULT_MUSIC,
) -> Found:
    """Stamp the export in ``out_dir``. Returns FAIL (not a crash) when
    a streamed-music file the build plays is missing."""
    if not out_dir.is_dir():
        return Found(
            lines=[
                f"Export folder not found: {out_dir} is not a directory.",
                "Point the command at a Godot Web export (the folder holding index.html).",
            ],
            fields={"found": 0},
        )
    html_path = out_dir / "index.html"
    if notes_only:
        if html_path.is_file():
            html_path.write_text(
                _ensure_notes_script(html_path.read_text(encoding="utf-8")),
                encoding="utf-8",
                newline="\n",
            )
        return Found(
            lines=[f"notes script ensured in {out_dir} (notes-only stamp)"],
            status="PASS",
            fields={"build_id": "notes", "notes_only": 1, "found": 1},
        )
    missing = [rel for rel in music if not (root / rel).is_file()]
    if missing:
        return Found(
            lines=[
                "Streamed music is missing from the game tree, and the web "
                "build plays it from music/ next to the export:",
                *[f"  missing: {rel}" for rel in missing],
                "The stamp was NOT applied — shipping without it would "
                "ship a silent build.",
            ],
            status="FAIL",
            fields={"found": 1, "missing_music": len(missing)},
        )
    music_dir = out_dir / "music"
    music_dir.mkdir(exist_ok=True)
    for rel in music:
        src = root / rel
        (music_dir / src.name).write_bytes(src.read_bytes())
    build_id = _binary_id(out_dir, root)
    (out_dir / "build_id.txt").write_text(build_id + "\n", encoding="utf-8")
    if html_path.is_file():
        html_path.write_text(
            _patch_export_html(html_path.read_text(encoding="utf-8"), build_id),
            encoding="utf-8",
            newline="\n",
        )
    sw_path = out_dir / "index.service.worker.js"
    if sw_path.is_file():
        sw_path.write_text(
            _patch_service_worker(sw_path.read_text(encoding="utf-8"), build_id),
            encoding="utf-8",
            newline="\n",
        )
    return Found(
        lines=[
            f"stamped {out_dir} with build id {build_id}",
            f"music copied: {', '.join(Path(rel).name for rel in music)}",
            "index.html cache-busted (?v=), build id assigned, notes script ensured",
        ],
        status="PASS",
        fields={"build_id": build_id, "notes_only": 0, "found": 1},
    )


def postexport_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    target = Path(str(getattr(ctx.args, "target", ""))).expanduser()
    if not target.is_absolute():
        target = Path.cwd() / target
    music_arg = getattr(ctx.args, "music", None)
    music = (
        tuple(part.strip() for part in str(music_arg).split(",") if part.strip())
        if music_arg
        else DEFAULT_MUSIC
    )
    found = stamp_export(
        target,
        root,
        notes_only=bool(getattr(ctx.args, "notes_only", False)),
        music=music,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


# ---------------------------------------------------------------------------
# notes — publish the notes data onto a site (the demo's notes-site)
# ---------------------------------------------------------------------------


def _load_json_object(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


def publish_notes(root: Path, site: Path) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the notes data")
    version = _load_json_object(root / "scripts" / "data" / "version.json")
    changelog = _load_json_object(root / "scripts" / "data" / "changelog.json")
    missing = [
        rel
        for rel, data in (
            ("scripts/data/version.json", version),
            ("scripts/data/changelog.json", changelog),
        )
        if not data
    ]
    data_dir = site / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "version.json").write_text(
        json.dumps(version, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (data_dir / "changelog.json").write_text(
        json.dumps(changelog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    payload = {"version": version, "changelog": changelog}
    (data_dir / "notes.js").write_text(
        "window.__wdbNotes = %s;\n" % json.dumps(payload, ensure_ascii=False),
        encoding="utf-8",
    )
    label = str(version.get("label") or "")
    entries = changelog.get("entries")
    entry_count = len(entries) if isinstance(entries, list) else 0
    lines = [
        f"notes published to {data_dir}: version.json, changelog.json, notes.js",
        f"label={label or '(none)'} entries={entry_count}",
    ]
    for rel in missing:
        lines.append(f"note: {rel} was missing or empty in the game tree; wrote {{}}")
    return Found(
        lines=lines,
        status="PASS",
        fields={"label": label, "entries": entry_count, "site": str(site), "found": 1},
    )


def notes_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    site_arg = getattr(ctx.args, "site", None)
    site = Path(str(site_arg)).expanduser() if site_arg else root / "site"
    if not site.is_absolute():
        site = root / site
    found = publish_notes(root, site)
    ctx.out.extend(found.lines)
    return found.status, found.fields


# ---------------------------------------------------------------------------
# export — the Web export (the demo's export-web, minus --archives)
# ---------------------------------------------------------------------------

_MCP_AUTOLOAD = re.compile(r"(?m)^_mcp_game_helper=.*\n")


def parse_presets(text: str) -> list[str]:
    """Preset names from export_presets.cfg, in file order."""
    names: list[str] = []
    in_preset = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            in_preset = stripped.startswith("[preset.")
            continue
        if in_preset:
            match = re.match(r'^name\s*=\s*"([^"]*)"', stripped)
            if match:
                names.append(match.group(1))
                in_preset = False
    return names


def _find_godot(explicit: str | None) -> Path | None:
    if explicit:
        path = Path(explicit).expanduser()
        return path if path.is_file() else None
    env = os.environ.get("GODOT_BIN")
    if env and Path(env).is_file():
        return Path(env)
    found = shutil.which("godot")
    return Path(found) if found else None


def _run_step(argv: list[str], timeout: int) -> tuple[int, str]:
    """Run one export step; returns (exit code, last output line)."""
    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"
    except OSError as exc:
        return 126, str(exc)
    tail = (proc.stdout + proc.stderr).strip().splitlines()
    return proc.returncode, (tail[-1] if tail else "")


def run_export(
    root: Path,
    out_dir: Path,
    *,
    godot: str | None = None,
    preset: str = "Web",
    debug: bool = False,
    timeout: int = 900,
) -> Found:
    """The export pipeline: mips -> import -> export -> postexport.

    Side effects on the game tree are undone before returning: the
    .import files the mips flip changed are restored from snapshots,
    and the godot_ai autoload line stripped for the export is put
    back (a headless export with no addons/ would otherwise bake a
    missing autoload into the pack — the demo's reason for stripping).
    """
    if not root.is_dir():
        return _missing_root(root, "the export")
    presets_file = root / "export_presets.cfg"
    if not (root / "project.godot").is_file() or not presets_file.is_file():
        return Found(
            lines=[
                f"{root} is not a Godot project with export presets "
                "(project.godot / export_presets.cfg missing).",
                "There is nothing to export here; point --root at a game repo.",
            ],
            fields={"found": 0},
        )
    presets = parse_presets(presets_file.read_text(encoding="utf-8", errors="replace"))
    wanted = "Web Debug" if debug else preset
    if wanted not in presets:
        return Found(
            lines=[
                f"No preset named {wanted!r} in export_presets.cfg.",
                "Presets present: " + (", ".join(presets) if presets else "(none)"),
            ],
            fields={"found": 0, "preset": wanted},
        )
    exe = _find_godot(godot)
    if exe is None:
        return Found(
            lines=[
                "No Godot executable found (looked at --godot, $GODOT_BIN, "
                "and `godot` on PATH).",
                "Install Godot or pass --godot with the binary's path; "
                "nothing was exported.",
            ],
            fields={"found": 0, "preset": wanted},
        )

    lines: list[str] = [f"export {wanted!r} from {root} using {exe}"]
    snapshots: dict[Path, str] = {}
    for path in _mip_imports(root):
        snapshots[path] = path.read_bytes().decode("utf-8")
    project_path = root / "project.godot"
    project_original = project_path.read_text(encoding="utf-8")

    def restore() -> int:
        restored = 0
        for path, original in snapshots.items():
            if path.is_file() and path.read_bytes().decode("utf-8") != original:
                path.write_text(original, encoding="utf-8", newline="")
                restored += 1
        if project_path.read_text(encoding="utf-8") != project_original:
            project_path.write_text(project_original, encoding="utf-8")
        return restored

    failed_step = ""
    try:
        counts, changed = apply_mips(root, write=True)
        lines.append(
            f"step texture_mips flipped={counts['on']} inserted={counts['insert']}"
        )
        code, tail = _run_step(
            [str(exe), "--headless", "--path", str(root), "--import"], timeout
        )
        lines.append(f"step godot-import exit={code}" + (f" ({_clip(tail)})" if tail else ""))
        if code != 0:
            failed_step = "godot-import"
        else:
            stripped, n = _MCP_AUTOLOAD.subn("", project_original)
            if n:
                project_path.write_text(stripped, encoding="utf-8")
            out_dir.mkdir(parents=True, exist_ok=True)
            mode = "--export-debug" if debug else "--export-release"
            code, tail = _run_step(
                [
                    str(exe),
                    "--headless",
                    "--path",
                    str(root),
                    mode,
                    wanted,
                    str(out_dir / "index.html"),
                ],
                timeout,
            )
            lines.append(
                f"step godot-export exit={code}" + (f" ({_clip(tail)})" if tail else "")
            )
            if code != 0:
                failed_step = "godot-export"
    finally:
        restored = restore()
    lines.append(f"import sidecars restored={restored}")
    if failed_step:
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": wanted, "failed_step": failed_step},
        )
    stamp = stamp_export(out_dir, root)
    lines.extend(f"postexport: {line}" for line in stamp.lines)
    if stamp.status != "PASS":
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": wanted, "failed_step": "postexport"},
        )
    (out_dir / ".nojekyll").touch()
    files = sorted(
        f"{p.name} {p.stat().st_size}" for p in out_dir.iterdir() if p.is_file()
    )
    lines.append("files: " + ", ".join(files))
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "found": 1,
            "preset": wanted,
            "out": str(out_dir),
            "build_id": stamp.fields.get("build_id", ""),
        },
    )


def export_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    out_arg = getattr(ctx.args, "out", None)
    debug = bool(getattr(ctx.args, "debug", False))
    if out_arg:
        out_dir = Path(str(out_arg)).expanduser()
        if not out_dir.is_absolute():
            out_dir = root / out_dir
    elif debug:
        return _export_debug_needs_out(ctx)
    else:
        out_dir = root / "_out" / "web"
    found = run_export(
        root,
        out_dir,
        godot=getattr(ctx.args, "godot", None),
        preset=str(getattr(ctx.args, "preset", None) or "Web"),
        debug=debug,
        timeout=int(getattr(ctx.args, "timeout", 900) or 900),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _export_debug_needs_out(ctx) -> tuple[str, dict]:
    ctx.out.line(
        "--debug needs --out DIR (a scratch folder): _out/web/ ships the "
        "release export only, as in the demo."
    )
    return "INFO", {"found": 0}
