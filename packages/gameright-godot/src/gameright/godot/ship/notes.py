from __future__ import annotations
import json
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
