from __future__ import annotations
import os
import re
import shutil
import subprocess
from pathlib import Path
from gameright.core.found import Found, _clip, _root
from .. import pngimg
from ..imgops import compose_group, crop_region, montage, scale_exact


def show_split_item(text: str) -> tuple[str, str]:
    """PATH or PATH=description (the demo's rule: the '=' counts only
    when the tail has no path separator and the head names a file)."""
    head, sep, tail = str(text).rpartition("=")
    if sep and "/" not in tail and "\\" not in tail and "." in Path(head).name:
        return head, tail
    return str(text), ""


def show_sanitize(name: str) -> str:
    out = re.sub(r"[^A-Za-z0-9._-]+", "-", str(name)).strip(".-")[:40]
    return out or "sheet"


def show_flow_key(path: Path) -> str:
    """The flow name for a shot-flow frame path, else ""."""
    parts = path.parts
    if "shot-flow" in parts:
        i = parts.index("shot-flow")
        if i + 1 < len(parts):
            return parts[i + 1]
    return ""


def show_parse_groups(items: list[str], group_specs: list[str]) -> list[tuple[str, list[tuple[Path, str]]]]:
    """(group name, [(path, desc)]) in first-seen order. Bare items
    under a shot-flow/<flow>/ folder group by flow; other bare items
    are one-picture groups named for their folder; --groups specs are
    "NAME:PATH=desc;PATH=desc" (the registry has no nargs+ option, so
    one spec carries its members)."""
    groups: dict[str, list[tuple[Path, str]]] = {}

    def add(name: str, path: Path, desc: str) -> None:
        groups.setdefault(name, []).append((path, desc))

    for spec in group_specs:
        name, _, members = str(spec).partition(":")
        for member in [m for m in members.split(";") if m]:
            p, d = show_split_item(member)
            add(name.strip() or "group", Path(p).expanduser(), d)
    for item in items:
        p, d = show_split_item(item)
        path = Path(p).expanduser()
        key = show_flow_key(path)
        add(key or path.parent.name or path.stem, path, d)
    return list(groups.items())


def _open_first_sheet(path: Path) -> bool:
    """Best-effort open in the platform viewer; False when there is no
    viewer here (a headless box) — the staged folder is the result."""
    try:
        if os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
            return True
        for name in ("xdg-open", "open"):
            exe = shutil.which(name)
            if exe:
                subprocess.Popen([exe, str(path)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
    except OSError:
        return False
    return False


def build_show(root: Path, groups: list[tuple[str, list[tuple[Path, str]]]],
               ask: str, open_first: bool) -> Found:
    missing = [str(p) for _n, members in groups for p, _d in members if not p.is_file()]
    if missing:
        return Found(
            lines=["Not staged — these files do not exist:"] + [f"  {m}" for m in missing],
            status="FAIL", fields={"found": 0},
        )
    if not groups:
        return Found(
            lines=["Nothing to show: give PNG paths, or --groups NAME:PATH=desc;PATH=desc."],
            fields={"found": 0},
        )
    folder = root / "_logs" / "prove-view" / show_sanitize(ask)
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return Found(
            lines=[f"Could not create the staging folder {folder}: {exc.strerror or exc}."],
            status="FAIL", fields={"found": 0},
        )
    for old in folder.glob("*.png"):
        old.unlink()
    lines = [f"# shot show: {len(groups)} sheet(s) in {folder}"]
    used: set[str] = set()
    first: Path | None = None
    try:
        for name, members in groups:
            images = [pngimg.read(p) for p, _d in members]
            labels = [d or p.name for p, d in members]
            sheet = compose_group(images, labels)
            stem = show_sanitize(name)
            base, k = stem, 2
            while stem in used:
                stem, k = f"{base}-{k}", k + 1
            used.add(stem)
            target = folder / stem
            target = target.with_name(f"{len(used):02d}-{stem}.png")
            pngimg.write(target, sheet)
            if first is None:
                first = target
            lines.append(
                f"sheet {name}: {len(members)} picture(s) -> {target.name} "
                f"({sheet.width}x{sheet.height})")
    except pngimg.PngError as exc:
        return Found(lines=[f"A picture is not readable: {exc}."], status="FAIL",
                     fields={"found": 0})
    opened = bool(open_first and first is not None and _open_first_sheet(first))
    lines.append(
        f"opened: {first.name if opened else 'nothing (no viewer here; the folder above is the result)'}")
    return Found(lines=lines, status="PASS",
                 fields={"sheets": len(used), "opened": 1 if opened else 0, "found": 1})


def show(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    groups = show_parse_groups(
        [str(v) for v in (getattr(args, "items", None) or [])],
        [str(v) for v in (getattr(args, "groups", None) or [])],
    )
    found = build_show(
        root, groups,
        ask=str(getattr(args, "ask", "ask") or "ask"),
        open_first=not bool(getattr(args, "no_open", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
