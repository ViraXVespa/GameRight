from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    ship_config,
)
from .itch import _pages_only_refusal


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
