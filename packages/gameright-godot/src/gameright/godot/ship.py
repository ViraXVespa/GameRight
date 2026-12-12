"""``gameright ship``: release exports and publishing, rebuilt from release.py.

The tools audit assigns the demo's release.py to the ship group minus
the week ritual: ``gameright ship`` = release's web export / Pages.
Since issue #112 the group serves the tree's *declared target*: a
``ship`` section in design/routes.yaml (see
``gameright.core.found.ship_config``) names pages (the Web/Pages
flow below, the default a demo-era tree gets undeclared) or itch
(platform builds for itch.io channels, modelled on the game repo's
protocol/itch-ship-pipeline.md). Since issue #154 a pages tree can
instead declare a *content source* (``source:`` in the same
section): a folder holding a static site, which the export
assembles into the publish folder as it stands — no Godot steps —
for trees whose Pages site is content (docs, a showroom, a project
page) rather than a game build. The declaration is the whole
switch: a site folder merely existing in a tree changes nothing.
Upload itself is deliberately NOT
part of either path: the itch path ends at the verified, zipped
upload unit plus a printed release-time summary — no tooling holds
the itch account. What is NOT ported, deliberately:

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

    mips        enable texture mipmaps on 3D world imports (the
                pre-export flip the export step depends on), over
                the folders the tree's ship section declares as
                mip_dirs — or, undeclared, the default folders the
                command names (assets/sprites, assets/tiles,
                assets/props, assets/fx)
    export      the export for the tree's declared target. Pages:
                mips, import, export, postexport, run in a
                scratch copy of the tree so the tree itself is
                never written (the demo's export-web, minus
                --archives) — or, when the
                tree declares a content source, the assembly of
                that folder into the publish folder, stamped with
                a content build id, no Godot steps at all. Itch:
                import, export the configured preset, verify the
                promised artifacts, stamp the version, and with
                --zip pack the upload unit — the tree itself is
                never patched.
    check       prove the tree's declared target is ready to
                export: config, preset, Godot binary, export
                templates for its version, version source — or,
                for a declared content site, the declaration
                itself: the source folder, its files, its index
                page
    postexport  stamp a Web export: build id from the binary,
                cache-busted shell, notes script, and the streamed
                music the tree's ship section declares (or --music
                names) copied in — a tree that declares no music
                stamps without it and says so (pages target only —
                refused on an itch tree)
    notes       copy version/changelog JSON onto a Pages site as
                loose data files plus a notes.js payload
                (pages target only — refused on an itch tree)

Writers take ``--root`` like the look group; a tree that lacks what a
command needs degrades to plain-words INFO with exit 0, except where
shipping the result would be a genuine defect (a postexport stamp
missing music the tree declared, an export step that fails) — those
are FAIL, in plain words.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from gameright.core.changelog import (
    EntryError,
    base_from,
    derive_version,
    git_tags,
    load_entries,
    read_mode,
)
from gameright.core.deps import find_program
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    ship_config,
)

# ---------------------------------------------------------------------------
# mips — enable texture mipmaps (the demo's mips)
# ---------------------------------------------------------------------------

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
# Music the browser streams itself; export_presets.cfg keeps it out
# of the pck, so the stamp copies it next to the export. Which files
# those are is the tree's own declaration — the ship section's music
# list in design/routes.yaml (see gameright.core.found.ship_config),
# or --music on the command. There is no built-in list: a tree that
# declares no music stamps with no streamed music, and says so.
NO_MUSIC_LINE = (
    "no streamed music copied: this tree declares no ship music "
    "(declare the files with music: in the ship section of "
    "design/routes.yaml, or pass --music)"
)


def _declared_music(root: Path) -> tuple[tuple[str, ...] | None, str]:
    """(music, problem) for a tree's declared streamed music.

    music is None when the declaration cannot be read (problem
    says why, in plain words); otherwise it is the declared list,
    empty when the tree declares no music at all.
    """
    config, problem = ship_config(root)
    if problem:
        return None, problem
    if config["music"] is not None:
        return config["music"], ""
    return (), ""


def _version_label(root: Path) -> str:
    path = root / "scripts" / "data" / "version.json"
    if not path.is_file():
        return "dev"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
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
    if "/data/" not in text:
        text = DATA_FETCH + text
    return text


def stamp_export(
    out_dir: Path,
    root: Path,
    *,
    notes_only: bool = False,
    music: tuple[str, ...] | None = None,
) -> Found:
    """Stamp the export in ``out_dir``.

    ``music`` is the streamed-music list to copy in: an explicit
    tuple when the caller names one (--music, or a test), or None
    to read the tree's own declaration (the ship section's music
    list). Returns FAIL (not a crash) when a music file the list
    names is missing from the tree — the tree declared that music,
    so its absence is a defect. An empty list — a tree that
    declares no music — stamps without music and says so on the
    NO_MUSIC_LINE; nothing is owed, so nothing can be missing.
    """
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
    if music is None:
        music, problem = _declared_music(root)
        if problem:
            return Found(
                lines=[
                    problem,
                    "The stamp was NOT applied: the tree's ship "
                    "declaration must be readable before its music "
                    "can be honoured.",
                ],
                status="FAIL",
                fields={"found": 0, "error": "ship-config"},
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
    if music:
        music_dir = out_dir / "music"
        music_dir.mkdir(exist_ok=True)
        for rel in music:
            src = root / rel
            (music_dir / src.name).write_bytes(src.read_bytes())
        music_line = (
            f"music copied: {', '.join(Path(rel).name for rel in music)}"
        )
    else:
        music_line = NO_MUSIC_LINE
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
            music_line,
            "index.html cache-busted (?v=), build id assigned, notes script ensured",
        ],
        status="PASS",
        fields={
            "build_id": build_id,
            "notes_only": 0,
            "found": 1,
            "music_files": len(music),
        },
    )


def postexport_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    refusal = _pages_only_refusal(root, "postexport")
    if refusal is not None:
        ctx.out.extend(refusal.lines)
        return refusal.status, refusal.fields
    target = Path(str(getattr(ctx.args, "target", ""))).expanduser()
    if not target.is_absolute():
        target = Path.cwd() / target
    music_arg = getattr(ctx.args, "music", None)
    # --music overrides the tree's declaration; without it the
    # stamp reads the declaration itself (None), so an undeclaring
    # tree stamps with no music instead of owing the demo's files.
    music = (
        tuple(part.strip() for part in str(music_arg).split(",") if part.strip())
        if music_arg
        else None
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


def _load_json_object(path: Path) -> tuple[dict, str]:
    """(data, note) for one notes data file.

    The note is "" when the file yielded a non-empty object; otherwise
    it says plainly why not — missing, empty, or unreadable (with the
    reader's reason) — so the publish note names the real cause instead
    of calling a present-but-corrupt file "missing or empty". A
    non-UTF-8 file is unreadable, not a traceback.
    """
    if not path.is_file():
        return {}, "was missing in the game tree"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {}, f"could not be read in the game tree ({exc})"
    if not isinstance(raw, dict) or not raw:
        return {}, "was empty in the game tree"
    return raw, ""


def publish_notes(root: Path, site: Path) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the notes data")
    version, version_note = _load_json_object(root / "scripts" / "data" / "version.json")
    changelog, changelog_note = _load_json_object(root / "scripts" / "data" / "changelog.json")
    missing = [
        (rel, note)
        for rel, note in (
            ("scripts/data/version.json", version_note),
            ("scripts/data/changelog.json", changelog_note),
        )
        if note
    ]
    data_dir = site / "data"
    try:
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
    except OSError as exc:
        return Found(
            lines=[
                f"notes could not be published to {data_dir}: "
                f"{exc.strerror or exc}. The site path must be a folder "
                "this process can create and write in.",
            ],
            status="FAIL",
            fields={"found": 0, "site": str(site)},
        )
    label = str(version.get("label") or "")
    entries = changelog.get("entries")
    entry_count = len(entries) if isinstance(entries, list) else 0
    lines = [
        f"notes published to {data_dir}: version.json, changelog.json, notes.js",
        f"label={label or '(none)'} entries={entry_count}",
    ]
    for rel, note in missing:
        lines.append(f"note: {rel} {note}; wrote {{}}")
    return Found(
        lines=lines,
        status="PASS",
        fields={"label": label, "entries": entry_count, "site": str(site), "found": 1},
    )


def notes_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    refusal = _pages_only_refusal(root, "notes")
    if refusal is not None:
        ctx.out.extend(refusal.lines)
        return refusal.status, refusal.fields
    site_arg = getattr(ctx.args, "site", None)
    if site_arg:
        # An explicit --site is read relative to the root when it is
        # not absolute; the default is the root's own site folder.
        # Joining the root onto the DEFAULT a second time was the bug:
        # with a relative root the default (root / "site") is not
        # absolute, so it was joined again and the notes landed in
        # root/root/site.
        site = Path(str(site_arg)).expanduser()
        if not site.is_absolute():
            site = root / site
    else:
        site = root / "site"
    found = publish_notes(root, site)
    ctx.out.extend(found.lines)
    return found.status, found.fields


# ---------------------------------------------------------------------------
# export — the Web export (the demo's export-web, minus --archives)
# ---------------------------------------------------------------------------

_MCP_AUTOLOAD = re.compile(r"(?m)^_mcp_game_helper=.*\n")


def parse_presets(text: str) -> list[str]:
    """Preset names from export_presets.cfg, in file order.

    The names-only view of parse_preset_details (issue #317): the
    preset file has one reader, and this derives its subset from
    it. The scanner this replaced also read a name= line out of a
    preset's options section; on every file Godot writes the two
    agreed exactly.
    """
    return [preset["name"] for preset in parse_preset_details(text)]


def _find_godot(explicit: str | None) -> Path | None:
    """Resolve the Godot binary through gameright-core's one finder.

    This module's own copy (explicit -> $GODOT_BIN -> PATH, with no
    pinned-install fallback — so `ship export` found no Godot on a
    machine where Godot lives only as the pinned home install) was
    retired in the step-5 consolidation: the resolution is
    ``gameright.core.deps.find_program`` over deps.toml's [godot]
    entry, the same one the gates and shot's capture use. The name
    stays as this module's seam over it.
    """
    return find_program("godot", explicit)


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

    The pipeline's steps write to the project: the mips flip
    rewrites .import sidecars, and the export needs the godot_ai
    autoload line stripped from project.godot (a headless export
    with no addons/ would bake a missing autoload into the pack —
    the demo's reason for stripping). Those writes land in a
    scratch copy of the tree, never in the tree itself, so the
    export is failure-atomic: a failed, interrupted or hard-killed
    export leaves the user's tree byte-unchanged, by construction
    rather than by a restore a kill can outrun (issue #302). The
    postexport stamp reads the real tree (its music declaration,
    its version label) and writes only to the export folder.
    """
    if not root.is_dir():
        return _missing_root(root, "the export")
    mip_dirs, _declared, config_problem = _mip_dirs(root)
    if config_problem:
        return Found(
            lines=[
                config_problem,
                "The export did not run: fix the ship section in "
                "design/routes.yaml first.",
            ],
            status="FAIL",
            fields={"found": 0, "error": "ship-config"},
        )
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
                "`godot` on PATH, and the pinned install).",
                "Install Godot or pass --godot with the binary's path; "
                "nothing was exported.",
            ],
            fields={"found": 0, "preset": wanted},
        )

    lines: list[str] = [f"export {wanted!r} from {root} using {exe}"]
    failed_step = ""
    try:
        scratch = tempfile.TemporaryDirectory(prefix="gameright-export-")
    except OSError as exc:
        return Found(
            lines=[
                lines[0],
                "The export did not run: no scratch folder could be "
                f"created ({exc.strerror or exc}); the tree was not touched.",
            ],
            status="FAIL",
            fields={"found": 1, "preset": wanted, "failed_step": "prepare-scratch"},
        )
    with scratch:
        work = Path(scratch.name) / "tree"
        try:
            shutil.copytree(root, work, symlinks=True)
        except OSError as exc:
            return Found(
                lines=[
                    lines[0],
                    "The export did not run: the tree could not be "
                    f"copied to the scratch folder ({exc.strerror or exc}); "
                    "the tree was not touched.",
                ],
                status="FAIL",
                fields={
                    "found": 1,
                    "preset": wanted,
                    "failed_step": "prepare-scratch",
                },
            )
        project_path = work / "project.godot"
        project_original = project_path.read_text(encoding="utf-8")
        counts, changed = apply_mips(work, write=True, dirs=mip_dirs)
        lines.append(
            f"step texture_mips flipped={counts['on']} inserted={counts['insert']}"
        )
        code, tail = _run_step(
            [str(exe), "--headless", "--path", str(work), "--import"], timeout
        )
        lines.append(f"step godot-import exit={code}" + (f" ({_clip(tail)})" if tail else ""))
        if code != 0:
            failed_step = "godot-import"
        else:
            stripped, n = _MCP_AUTOLOAD.subn("", project_original)
            if n:
                project_path.write_text(stripped, encoding="utf-8")
            try:
                out_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                lines.append(
                    f"step prepare-output failed: cannot create {out_dir} "
                    f"({exc.strerror or exc})"
                )
                failed_step = "prepare-output"
            if not failed_step:
                mode = "--export-debug" if debug else "--export-release"
                code, tail = _run_step(
                    [
                        str(exe),
                        "--headless",
                        "--path",
                        str(work),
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
    lines.append("tree untouched: the pipeline ran in a scratch copy of the tree")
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


# ---------------------------------------------------------------------------
# content sites — the pages target's declared source (issue #154)
#
# A pages tree whose site is static content rather than a game build
# declares the folder in its ship section (``source: site``). The
# export is an assembly, not a build: the folder is copied into the
# publish folder as it stands and stamped with a build id taken from
# the content itself (the Web stamp's rule — the id follows the
# bytes — with the site's files standing in for the export binary).
# No Godot steps run, and the source is never written to. A tree
# that declares no source is untouched by any of this: the pages
# target keeps meaning the Web build, even when a site-shaped
# folder happens to sit in the tree.
# ---------------------------------------------------------------------------


def _content_files(source_dir: Path) -> list[Path]:
    """The site's files, sorted by tree-relative path."""
    return sorted(
        (p for p in source_dir.rglob("*") if p.is_file()),
        key=lambda p: p.relative_to(source_dir).as_posix(),
    )


def _content_problem(source_dir: Path, source: str) -> str:
    """Why the declared source cannot ship, or "" when it can.

    Shared by the export and the check so both name the same
    defects in the same words: the folder is not there, it holds
    nothing, or it has no index page at its top.
    """
    if not source_dir.is_dir():
        return (
            f"the declared content source {source}/ is not in the "
            "tree — the ship section names a folder the export "
            "assembles, and that folder does not exist"
        )
    if not _content_files(source_dir):
        return (
            f"the declared content source {source}/ holds no "
            "files — there is no site to assemble"
        )
    if not (source_dir / "index.html").is_file():
        return (
            f"the declared content source {source}/ has no "
            "index.html at its top — a Pages site needs an index "
            "page"
        )
    return ""


def run_export_content(root: Path, out_dir: Path, *, source: str) -> Found:
    """Assemble a declared content site into the publish folder.

    The declared folder is copied file for file (same-named files
    in the publish folder are overwritten; nothing there is
    deleted), then stamped the way the Web path stamps its folder:
    a build_id.txt whose id is the hash of the assembled content,
    and a .nojekyll. A source that cannot ship — missing, empty,
    no index page — FAILs before anything is written: the tree
    declared this site, so its absence is a defect, not a degrade.
    """
    if not root.is_dir():
        return _missing_root(root, "the export")
    source_dir = root / source
    problem = _content_problem(source_dir, source)
    if problem:
        return Found(
            lines=[
                problem + ".",
                "Nothing was exported.",
            ],
            status="FAIL",
            fields={
                "found": 1,
                "target": "pages",
                "source": source,
                "failed_step": "content-source",
            },
        )
    source_resolved = source_dir.resolve()
    out_resolved = out_dir.resolve()
    if (
        out_resolved == source_resolved
        or source_resolved in out_resolved.parents
        or out_resolved in source_resolved.parents
    ):
        return Found(
            lines=[
                f"The publish folder {out_dir} and the declared "
                f"content source {source_dir} overlap — the export "
                "copies the source into the publish folder, so the "
                "two must be separate folders.",
                "Nothing was exported; pass --out with a folder "
                "outside the source (and the source outside it).",
            ],
            status="FAIL",
            fields={
                "found": 1,
                "target": "pages",
                "source": source,
                "failed_step": "content-out",
            },
        )
    files = _content_files(source_dir)
    digest = hashlib.sha256()
    total = 0
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        for path in files:
            rel = path.relative_to(source_dir)
            data = path.read_bytes()
            digest.update(rel.as_posix().encode("utf-8"))
            digest.update(data)
            total += len(data)
            dest = out_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
    except OSError as exc:
        return Found(
            lines=[
                f"The content site could not be assembled into "
                f"{out_dir}: {exc.strerror or exc}.",
                "The publish folder must be one this process can "
                "create and write in.",
            ],
            status="FAIL",
            fields={
                "found": 1,
                "target": "pages",
                "source": source,
                "failed_step": "content-copy",
            },
        )
    build_id = digest.hexdigest()[:16]
    (out_dir / "build_id.txt").write_text(build_id + "\n", encoding="utf-8")
    (out_dir / ".nojekyll").touch()
    listing = ", ".join(
        f"{p.relative_to(source_dir).as_posix()} {p.stat().st_size}" for p in files
    )
    return Found(
        lines=[
            f"export content site (pages target, source {source}/) from {root}",
            f"assembled {len(files)} file(s), {total} bytes into {out_dir}",
            f"stamped {out_dir} with build id {build_id} (the id follows the content)",
            "files: " + listing,
        ],
        status="PASS",
        fields={
            "found": 1,
            "target": "pages",
            "source": source,
            "out": str(out_dir),
            "build_id": build_id,
            "files": len(files),
        },
    )


def export_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    config, problem = ship_config(root)
    if problem:
        ctx.out.line(problem)
        ctx.out.line(
            "ship export did not run: fix the ship section in "
            "design/routes.yaml first."
        )
        return "FAIL", {"found": 0, "error": "ship-config"}
    debug = bool(getattr(ctx.args, "debug", False))
    zip_it = bool(getattr(ctx.args, "zip", False))
    out_arg = getattr(ctx.args, "out", None)
    timeout = int(getattr(ctx.args, "timeout", 900) or 900)
    if config["target"] == "itch":
        if debug:
            ctx.out.line(
                "--debug exports the Web Debug preset, a pages-target "
                "mode; this tree's ship target is itch. Nothing was "
                "exported."
            )
            return "INFO", {"found": 0, "target": "itch"}
        if out_arg:
            ctx.out.line(
                "The itch target exports where the configured preset's "
                "export_path points; --out applies to the pages target "
                "only. Nothing was exported."
            )
            return "INFO", {"found": 0, "target": "itch"}
        found = run_export_itch(
            root,
            godot=getattr(ctx.args, "godot", None),
            preset=str(getattr(ctx.args, "preset", None) or config["preset"]),
            channel=config["channel"],
            zip_it=zip_it,
            timeout=timeout,
        )
        ctx.out.extend(found.lines)
        return found.status, found.fields
    if zip_it:
        ctx.out.line(
            "--zip packs an itch upload unit; this tree's ship target "
            "is pages, whose export publishes a folder, not a zip. "
            "Nothing was exported."
        )
        return "INFO", {"found": 0, "target": "pages"}
    if config["source"]:
        if debug:
            ctx.out.line(
                "--debug exports the Web Debug preset, a Godot-build "
                "mode; this tree's pages target is a declared "
                f"content site (source {config['source']}/), which "
                "has no presets. Nothing was exported."
            )
            return "INFO", {
                "found": 0,
                "target": "pages",
                "source": config["source"],
            }
        if getattr(ctx.args, "preset", None):
            ctx.out.line(
                "--preset names a Godot export preset; this tree's "
                "pages target is a declared content site (source "
                f"{config['source']}/), which has no presets — its "
                "export assembles the source as it stands. Nothing "
                "was exported."
            )
            return "INFO", {
                "found": 0,
                "target": "pages",
                "source": config["source"],
            }
        if out_arg:
            out_dir = Path(str(out_arg)).expanduser()
            if not out_dir.is_absolute():
                out_dir = root / out_dir
        else:
            out_dir = root / "_out" / "web"
        found = run_export_content(root, out_dir, source=config["source"])
        ctx.out.extend(found.lines)
        return found.status, found.fields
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
        preset=str(getattr(ctx.args, "preset", None) or config["preset"]),
        debug=debug,
        timeout=timeout,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _export_debug_needs_out(ctx) -> tuple[str, dict]:
    ctx.out.line(
        "--debug needs --out DIR (a scratch folder): _out/web/ ships the "
        "release export only, as in the demo."
    )
    return "INFO", {"found": 0}


# ---------------------------------------------------------------------------
# ship targets — the itch path and the readiness check (issue #112)
#
# The pages path above is the demo's. The itch path is modelled on the
# game repo's own hand-rolled pipeline (protocol/itch-ship-pipeline.md
# in WhatDwellsBelow, its tools/build.py): headless import, export the
# named preset, verify the artifacts the preset promises, stamp the
# version from the changelog scheme, and — with --zip — pack the
# export folder's contents as the upload unit. The tree itself is
# never patched: a build contains exactly the tree's content. The
# upload itself is release-time browser work, deliberately — no
# tooling holds the itch account, so the path ends at the verified
# upload unit plus a printed summary of the release-time steps.
# ---------------------------------------------------------------------------


def parse_preset_details(text: str) -> list[dict]:
    """One dict per preset: name, platform, export_path, embed_pck.

    parse_presets reads names only; the itch path also needs where a
    preset promises to write (its export_path) and whether the .pck
    travels inside the binary (binary_format/embed_pck in the
    preset's options) — together they name the artifacts an export
    must verify. embed_pck is None when the options do not name it.
    """
    presets: list[dict] = []
    current: dict | None = None
    in_options = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            match = re.match(r"\[preset\.(\d+)(\.options)?\]", stripped)
            if match and not match.group(2):
                current = {
                    "name": "",
                    "platform": "",
                    "export_path": "",
                    "embed_pck": None,
                }
                presets.append(current)
                in_options = False
            elif match:
                in_options = True
            else:
                current = None
                in_options = False
            continue
        if current is None:
            continue
        key, sep, value = stripped.partition("=")
        if not sep:
            continue
        key = key.strip()
        value = value.strip().strip('"')
        if in_options:
            if key.endswith("embed_pck"):
                current["embed_pck"] = value == "true"
        elif key in ("name", "platform", "export_path"):
            current[key] = value
    return presets


def _project_name(root: Path) -> str:
    """The game's display name from project.godot, else the folder name."""
    project = root / "project.godot"
    if project.is_file():
        text = project.read_text(encoding="utf-8", errors="replace")
        match = re.search(r'(?m)^config/name\s*=\s*"([^"]+)"', text)
        if match and match.group(1).strip():
            return match.group(1).strip()
    return root.name


def _godot_templates_version(exe: Path) -> tuple[str, str]:
    """(templates folder version, problem) for a Godot binary.

    The binary's --version prints e.g. "4.7.2.stable.official.<hash>";
    the export templates live in a folder named by its first four
    fields ("4.7.2.stable") — the game pipeline's rule.
    """
    code, tail = _run_step([str(exe), "--version"], 60)
    if code != 0:
        return "", f"the Godot binary at {exe} did not answer --version"
    fields = tail.strip().split(".")
    if len(fields) < 4 or not all(part.isdigit() for part in fields[:3]):
        return "", f"unreadable Godot version string: {tail.strip()!r}"
    return ".".join(fields[:4]), ""


def _export_templates_dir(version: str) -> Path:
    """Where the editor reads export templates for a version, per OS."""
    if sys.platform == "darwin":
        return (
            Path.home()
            / "Library"
            / "Application Support"
            / "Godot"
            / "export_templates"
            / version
        )
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        return base / "Godot" / "export_templates" / version
    data_home = Path(
        os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    )
    return data_home / "godot" / "export_templates" / version


def _templates_problem(exe: Path) -> tuple[str, str]:
    """(version, problem): problem is "" when the export templates
    for the binary's version are installed."""
    version, problem = _godot_templates_version(exe)
    if problem:
        return "", problem
    folder = _export_templates_dir(version)
    if not (folder / "version.txt").is_file():
        return version, (
            f"export templates for Godot {version} are not installed "
            f"(looked in {folder}): they are a separate download from "
            "the editor, the same release as the binary — install "
            "them before exporting"
        )
    return version, ""


def _ship_version(root: Path) -> tuple[str, str, str]:
    """(label, source, problem): the version an itch build stamps.

    The changelog scheme, as the game pipeline runs it: the tree's
    root version.json once a release has stamped it (a "version"
    other than the 0.0.0 placeholder), else the derived next
    version — the changelog's newest release raised by the largest
    pending entry bump, or that newest release itself when nothing
    pends. Derivation reuses gameright.core.changelog, the same
    machinery `gameright doc changelog next` reports.
    """
    stamped = root / "version.json"
    if stamped.is_file():
        try:
            data = json.loads(stamped.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            return "", "", f"version.json is present but cannot be read ({exc})"
        if isinstance(data, dict):
            value = str(data.get("version") or data.get("label") or "").strip()
            if value and value != "0.0.0":
                return value, "version.json", ""
    changelog_path = root / "CHANGELOG.md"
    text = ""
    if changelog_path.is_file():
        try:
            text = changelog_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            return "", "", f"CHANGELOG.md cannot be read ({exc})"
    entries, problems = load_entries(root / "changelog" / "unreleased")
    if problems:
        return "", "", (
            f"the pending changelog entries cannot be read: {problems[0]}"
        )
    try:
        base, source = base_from(git_tags(root), text)
    except EntryError as exc:
        return "", "", (
            f"no version source: {exc}. Stamp version.json at the "
            "tree root, or set up the changelog scheme (CHANGELOG.md "
            "plus changelog/unreleased/ entries)."
        )
    mode, mode_problem = read_mode(root / "changelog")
    if mode_problem:
        return "", "", mode_problem
    nxt = derive_version(base, entries, mode)
    if nxt is not None:
        return str(nxt), f"derived next version (base {base} from {source})", ""
    return str(base), f"the changelog's newest release (from {source})", ""


def _pages_only_refusal(root: Path, command: str) -> Found | None:
    """The refusal for a pages-only command on an itch-target tree.

    postexport stamps Web exports and notes publishes onto a Pages
    site; on a tree whose declared target is itch, either would put
    Web stamping on a platform build — refused in plain words,
    naming the target, before anything is written. A ship section
    that cannot be read refuses the same way: the declaration is
    what decides which target's machinery is safe to run.
    """
    config, problem = ship_config(root)
    if problem:
        return Found(
            lines=[
                problem,
                f"ship {command} did not run: the tree's ship "
                "declaration must be readable before its target can "
                "be honoured.",
            ],
            status="FAIL",
            fields={"found": 0, "error": "ship-config"},
        )
    if config["target"] == "itch":
        return Found(
            lines=[
                f"This tree's ship target is itch (design/routes.yaml), "
                f"and ship {command} is a pages-target command — it "
                "works on Web exports and Pages sites only.",
                "Nothing was written. The itch path is `gameright "
                "ship export` (and `gameright ship check` proves the "
                "tree is ready for it).",
            ],
            status="FAIL",
            fields={"found": 0, "target": "itch", "error": "wrong-target"},
        )
    return None


def run_export_itch(
    root: Path,
    *,
    godot: str | None = None,
    preset: str,
    channel: str,
    zip_it: bool = False,
    timeout: int = 900,
) -> Found:
    """The itch export: import -> export -> verify -> stamp (-> zip).

    Preflight refuses in plain words before anything runs: the
    preset must exist and promise an export path, the Godot binary
    must be findable, the export templates for its version must be
    installed, and the version must have a source. Nothing in the
    tree is patched — the import's own cache is the only side
    effect, exactly as in the game pipeline.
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
    text = presets_file.read_text(encoding="utf-8", errors="replace")
    details = {d["name"]: d for d in parse_preset_details(text)}
    if preset not in details:
        return Found(
            lines=[
                f"No preset named {preset!r} in export_presets.cfg.",
                "Presets present: "
                + (", ".join(details) if details else "(none)"),
            ],
            fields={"found": 0, "preset": preset},
        )
    detail = details[preset]
    if not detail["export_path"]:
        return Found(
            lines=[
                f"Preset {preset!r} declares no export_path in "
                "export_presets.cfg.",
                "The itch target exports where the preset promises "
                "to write; give the preset an export path (the editor "
                "writes one when the preset is created) and try again.",
            ],
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "preset-export-path"},
        )
    exe = _find_godot(godot)
    if exe is None:
        return Found(
            lines=[
                "No Godot executable found (looked at --godot, $GODOT_BIN, "
                "`godot` on PATH, and the pinned install).",
                "Install Godot or pass --godot with the binary's path; "
                "nothing was exported.",
            ],
            fields={"found": 0, "preset": preset},
        )
    _version, templates_problem = _templates_problem(exe)
    if templates_problem:
        return Found(
            lines=[templates_problem, "Nothing was exported."],
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "export-templates"},
        )
    label, version_source, version_problem = _ship_version(root)
    if version_problem:
        return Found(
            lines=[
                version_problem,
                "Nothing was exported: an itch build ships stamped "
                "with its version, and this tree's version has no "
                "readable source.",
            ],
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "version"},
        )
    export_path = Path(detail["export_path"])
    if not export_path.is_absolute():
        export_path = root / export_path
    out_dir = export_path.parent
    lines: list[str] = [
        f"export {preset!r} (itch target, channel {channel}) from {root} using {exe}",
        f"version: {label} ({version_source})",
    ]
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        lines.append(
            f"step prepare-output failed: cannot create {out_dir} "
            f"({exc.strerror or exc})"
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "prepare-output"},
        )
    code, tail = _run_step(
        [str(exe), "--headless", "--path", str(root), "--import"], timeout
    )
    lines.append(f"step godot-import exit={code}" + (f" ({_clip(tail)})" if tail else ""))
    if code != 0:
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "godot-import"},
        )
    code, tail = _run_step(
        [
            str(exe),
            "--headless",
            "--path",
            str(root),
            "--export-release",
            preset,
            str(export_path),
        ],
        timeout,
    )
    lines.append(f"step godot-export exit={code}" + (f" ({_clip(tail)})" if tail else ""))
    if code != 0:
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "godot-export"},
        )
    artifacts: list[Path] = []
    problems: list[str] = []
    if export_path.is_file() and export_path.stat().st_size > 0:
        artifacts.append(export_path)
    else:
        problems.append(
            f"the export reported success but {export_path} is not "
            "there (or is empty) — the preset did not deliver what "
            "it promised"
        )
    pck = export_path.with_suffix(".pck")
    if detail["embed_pck"] is False:
        if pck.is_file() and pck.stat().st_size > 0:
            artifacts.append(pck)
        else:
            problems.append(
                f"the preset does not embed its .pck, but {pck} is "
                "not beside the export (or is empty) — the build "
                "would ship without its data"
            )
    elif pck.is_file() and pck.stat().st_size > 0:
        artifacts.append(pck)
    if problems:
        lines.extend(problems)
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "verify-artifacts"},
        )
    for artifact in artifacts:
        lines.append(
            f"artifact: {_rel(root, artifact)} {artifact.stat().st_size} bytes"
        )
    stamp = {
        "version": label,
        "channel": channel,
        "preset": preset,
        "platform": detail["platform"],
    }
    (out_dir / "version.json").write_text(
        json.dumps(stamp, indent=2) + "\n", encoding="utf-8"
    )
    lines.append(f"stamped {out_dir} with version {label} (version.json)")
    zip_path: Path | None = None
    if zip_it:
        project = _project_name(root).replace(" ", "")
        zip_path = out_dir.parent / f"{project}-{label}-{channel}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for artifact in sorted(out_dir.rglob("*")):
                if artifact.is_file():
                    zf.write(artifact, artifact.relative_to(out_dir))
        lines.append(
            f"upload unit: {zip_path} {zip_path.stat().st_size} bytes "
            "(the export folder's contents, zipped)"
        )
    unit = zip_path if zip_path is not None else out_dir
    platform = detail["platform"] or channel
    lines.append(
        f"release time: upload {unit.name} in the browser (itch.io "
        "project dashboard -> Uploads -> Upload new file), tick the "
        f"{platform} platform box, and save. No tooling holds the "
        "itch account — the browser upload is the route, deliberately."
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "found": 1,
            "target": "itch",
            "preset": preset,
            "channel": channel,
            "version": label,
            "out": str(out_dir),
            "zip": str(zip_path) if zip_path is not None else "",
        },
    )


def _build_ship_check_content(
    root: Path, config: dict, config_problem: str
) -> Found:
    """Prove a declared content site is ready to export.

    The content counterpart of the Godot readiness gate: what the
    export stands on is the declaration itself — the config must
    read clean, and the named source must be there, hold files, and
    carry an index page. No Godot input is consulted: a content
    site has no binary, no templates, no version stamp.
    """
    source = config["source"]
    source_dir = root / source
    problems: list[str] = []
    notes: list[str] = []
    if config_problem:
        problems.append(config_problem)
    problem = _content_problem(source_dir, source)
    if problem:
        problems.append(problem)
    else:
        files = _content_files(source_dir)
        total = sum(p.stat().st_size for p in files)
        notes.append(
            f"source: {source}/ ({len(files)} file(s), {total} bytes, "
            "index.html at its top)"
        )
    header = f"ship target: pages (content site, source {source}/)"
    fields = {"found": 1, "target": "pages", "source": source}
    if problems:
        lines = [
            header,
            "this tree is NOT ready to export:",
            *[f"  problem: {problem}" for problem in problems],
            *notes,
        ]
        return Found(
            lines=lines, status="FAIL", fields={**fields, "problems": len(problems)}
        )
    lines = [
        header,
        *notes,
        "ready: `gameright ship export` assembles this site into "
        "the publish folder (_out/web by default)",
    ]
    return Found(lines=lines, status="PASS", fields=fields)


def build_ship_check(root: Path, godot: str | None = None) -> Found:
    """Prove a tree's declared ship target is ready to export.

    The adoption gate: every input an export stands on is checked
    and every problem is listed in plain words — the ship config
    itself, the named preset (and, for itch, its export path), the
    Godot binary, the export templates for its version, and the
    version source. A declared content site stands on its
    declaration instead (see _build_ship_check_content). PASS
    means the tree is genuinely ready; FAIL lists what is missing,
    all of it, not just the first.
    """
    if not root.is_dir():
        return _missing_root(root, "the ship configuration")
    config, config_problem = ship_config(root)
    target = config["target"]
    preset = config["preset"]
    if target == "pages" and config["source"]:
        return _build_ship_check_content(root, config, config_problem)
    presets_file = root / "export_presets.cfg"
    if not (root / "project.godot").is_file() or not presets_file.is_file():
        return Found(
            lines=[
                f"{root} is not a Godot project with export presets "
                "(project.godot / export_presets.cfg missing).",
                "There is no ship target to check here; point --root "
                "at a game repo.",
            ],
            fields={"found": 0, "target": target},
        )
    problems: list[str] = []
    notes: list[str] = []
    if config_problem:
        problems.append(config_problem)
    text = presets_file.read_text(encoding="utf-8", errors="replace")
    details = {d["name"]: d for d in parse_preset_details(text)}
    detail = details.get(preset)
    if detail is None:
        problems.append(
            f"no preset named {preset!r} in export_presets.cfg "
            "(presets present: "
            + (", ".join(details) if details else "(none)")
            + ")"
        )
    elif target == "itch" and not detail["export_path"]:
        problems.append(
            f"preset {preset!r} declares no export_path — the itch "
            "target exports where the preset promises to write"
        )
    exe = _find_godot(godot)
    if exe is None:
        problems.append(
            "no Godot executable found (looked at --godot, $GODOT_BIN, "
            "`godot` on PATH, and the pinned install)"
        )
    else:
        version, templates_problem = _templates_problem(exe)
        if templates_problem:
            problems.append(templates_problem)
        else:
            notes.append(f"godot: {exe} (export templates for {version} installed)")
    label, version_source, version_problem = _ship_version(root)
    if version_problem:
        if target == "pages" and _version_label(root) != "dev":
            label = _version_label(root)
            notes.append(f"version: {label} (scripts/data/version.json)")
        else:
            problems.append(f"version source: {version_problem}")
    else:
        notes.append(f"version: {label} ({version_source})")
    if target == "pages" and config["music"]:
        missing_music = [
            rel for rel in config["music"] if not (root / rel).is_file()
        ]
        if missing_music:
            problems.append(
                "streamed music declared in the ship section is "
                "missing from the tree: " + ", ".join(missing_music)
            )
        else:
            notes.append(
                "music: "
                + ", ".join(config["music"])
                + " (declared in the ship section)"
            )
    header = f"ship target: {target} (preset {preset!r}"
    if target == "itch":
        header += f", channel {config['channel'] or '(undeclared)'}"
    header += ")"
    fields = {
        "found": 1,
        "target": target,
        "preset": preset,
        "channel": config["channel"],
    }
    if problems:
        lines = [
            header,
            "this tree is NOT ready to export:",
            *[f"  problem: {problem}" for problem in problems],
            *notes,
        ]
        return Found(
            lines=lines, status="FAIL", fields={**fields, "problems": len(problems)}
        )
    lines = [
        header,
        *notes,
        "ready: `gameright ship export` builds this tree's target",
    ]
    return Found(lines=lines, status="PASS", fields={**fields, "version": label})


def check_command(ctx) -> tuple[str, dict]:
    found = build_ship_check(_root(ctx), godot=getattr(ctx.args, "godot", None))
    ctx.out.extend(found.lines)
    return found.status, found.fields
