from __future__ import annotations
import hashlib
from pathlib import Path
from gameright.core.found import Found, _clip, _root
from .. import pngimg
from ..parse import _box, _float, _floats, _masks
from .pngio import _masked


def compare_pair(
    a_path: Path,
    b_path: Path,
    tol: int = 0,
    masks: list[tuple[int, int, int, int]] | None = None,
    out_png: Path | None = None,
) -> dict:
    """Compare two PNGs. status: same | changed | size | missing | unreadable."""
    row: dict = {"name": b_path.name, "changed_px": 0, "ratio": 0.0}
    if not a_path.is_file() or not b_path.is_file():
        row["status"] = "missing"
        return row
    if hashlib.sha256(a_path.read_bytes()).digest() == hashlib.sha256(b_path.read_bytes()).digest():
        # Byte-identical files are "same" only if the bytes are actually
        # a PNG: diff's contract is a PNG comparison, and the shortcut
        # must not let an unreadable pair pass unread. The two sides are
        # the same bytes, so one read speaks for both.
        try:
            pngimg.read(a_path)
        except pngimg.PngError as exc:
            row["status"] = "unreadable"
            row["error"] = f"{a_path.name}: {exc}"
            return row
        row["status"] = "same"
        return row
    try:
        ia = pngimg.read(a_path)
    except pngimg.PngError as exc:
        row["status"] = "unreadable"
        row["error"] = f"{a_path.name}: {exc}"
        return row
    try:
        ib = pngimg.read(b_path)
    except pngimg.PngError as exc:
        row["status"] = "unreadable"
        row["error"] = f"{b_path.name}: {exc}"
        return row
    if ia.size != ib.size:
        row.update(status="size", before=list(ia.size), after=list(ib.size), ratio=1.0)
        return row
    scale = ia.width / 1920.0
    pa, pb = ia.pixels, ib.pixels
    changed = 0
    max_delta = 0
    min_x, min_y, max_x, max_y = ia.width, ia.height, -1, -1
    heat = bytearray(len(pa)) if out_png is not None else None
    if heat is not None:
        for i in range(0, len(pa), 4):
            heat[i] = pa[i] // 2
            heat[i + 1] = pa[i + 1] // 2
            heat[i + 2] = pa[i + 2] // 2
            heat[i + 3] = 255
    for idx in range(0, len(pa), 4):
        delta = max(
            abs(pa[idx] - pb[idx]),
            abs(pa[idx + 1] - pb[idx + 1]),
            abs(pa[idx + 2] - pb[idx + 2]),
            abs(pa[idx + 3] - pb[idx + 3]),
        )
        if delta <= tol:
            continue
        px = idx // 4
        x, y = px % ia.width, px // ia.width
        if masks and _masked(x, y, masks, scale):
            continue
        changed += 1
        if delta > max_delta:
            max_delta = delta
        if x < min_x:
            min_x = x
        if x > max_x:
            max_x = x
        if y < min_y:
            min_y = y
        if y > max_y:
            max_y = y
        if heat is not None:
            heat[idx] = 255
            heat[idx + 1] = 0
            heat[idx + 2] = 0
            heat[idx + 3] = 255
    total = ia.width * ia.height
    row.update(
        status="changed" if changed else "same",
        changed_px=changed,
        ratio=round(changed / total, 6) if total else 0.0,
        max_delta=max_delta,
    )
    if changed:
        row["bbox"] = [min_x, min_y, max_x - min_x + 1, max_y - min_y + 1]
    if changed and out_png is not None and heat is not None:
        pngimg.write(out_png, pngimg.Image(ia.width, ia.height, bytes(heat)))
        row["diff_png"] = str(out_png)
    return row


def compare_dirs(
    a_dir: Path,
    b_dir: Path,
    tol: int = 0,
    masks: list[tuple[int, int, int, int]] | None = None,
    out_dir: Path | None = None,
) -> list[dict]:
    names = sorted({p.name for p in a_dir.glob("*.png")} | {p.name for p in b_dir.glob("*.png")})
    rows = []
    for name in names:
        if not (a_dir / name).is_file():
            rows.append({"status": "added", "name": name, "changed_px": 0, "ratio": 0.0})
        elif not (b_dir / name).is_file():
            rows.append({"status": "removed", "name": name, "changed_px": 0, "ratio": 0.0})
        else:
            out_png = (out_dir / (name[:-4] + ".diff.png")) if out_dir else None
            rows.append(compare_pair(a_dir / name, b_dir / name, tol, masks, out_png))
    return rows


def build_diff(
    before: Path,
    after: Path,
    *,
    tol: int = 0,
    max_ratio: float | None = None,
    masks: list[tuple[int, int, int, int]] | None = None,
    out_dir: Path | None = None,
) -> Found:
    if tol < 0:
        return Found(
            lines=[f"--tol must be 0 or more, got {tol}: a negative "
                   "tolerance counts every pixel as changed."],
            status="FAIL",
            fields={"found": 0},
        )
    if max_ratio is not None and max_ratio < 0:
        return Found(
            lines=[f"--max-ratio must be 0 or more, got {max_ratio}: "
                   "a negative limit fails even identical frames."],
            status="FAIL",
            fields={"found": 0},
        )
    # Round-15 audit F1: a missing named input, a file/folder pair
    # that cannot be compared, and an unreadable named input are
    # refusals (FAIL), not INFO — the command's whole job is to
    # operate on those inputs, and `shot show` plus the img group
    # already refuse the identical conditions with FAIL + exit 1.
    if not before.exists() or not after.exists():
        missing = before if not before.exists() else after
        return Found(
            lines=[
                f"Not found: {missing}.",
                "Diff compares two PNGs, or two folders of PNGs paired by file name.",
            ],
            status="FAIL",
            fields={"found": 0},
        )
    if before.is_dir() != after.is_dir():
        return Found(
            lines=["Give two PNG files or two folders of PNGs — one of each does not pair up."],
            status="FAIL",
            fields={"found": 0},
        )
    try:
        if before.is_dir():
            rows = compare_dirs(before, after, tol, masks, out_dir)
        else:
            out_png = (out_dir / (after.stem + ".diff.png")) if out_dir else None
            rows = [compare_pair(before, after, tol, masks, out_png)]
    except pngimg.PngError as exc:
        return Found(
            lines=[f"The diff PNG was not written: {exc}."],
            status="FAIL",
            fields={"found": 0},
        )
    bad = [r for r in rows if r["status"] in ("size", "missing", "added", "removed", "unreadable")]
    over = [r for r in rows if max_ratio is not None and r["ratio"] > max_ratio]
    changed_rows = [r for r in rows if r["status"] == "changed"]
    if bad or over:
        status = "FAIL"
    elif changed_rows:
        status = "INFO"
    else:
        status = "PASS"
    lines = [f"# shot diff: {before} vs {after} tol={tol}"]
    for r in rows:
        line = f"  {r['status']:<10} {r['name']} changed_px={r['changed_px']} ratio={r['ratio']}"
        if r["status"] == "changed":
            line += f" max_delta={r.get('max_delta')} bbox={r.get('bbox')}"
        if r.get("diff_png"):
            line += f" diff={r['diff_png']}"
        if r.get("error"):
            line += f" ({r['error']})"
        lines.append(line)
    if max_ratio is not None:
        lines.append(f"limit: max-ratio={max_ratio}; over it: {len(over)}")
    return Found(
        lines=lines,
        status=status,
        fields={
            "frames": len(rows),
            "same": sum(1 for r in rows if r["status"] == "same"),
            "changed": len(changed_rows),
            "bad": len(bad),
            "found": 1,
        },
    )


def diff(ctx) -> tuple[str, dict]:
    args = ctx.args
    masks, mask_err = _masks(getattr(args, "mask", ""))
    raw_ratio = getattr(args, "max_ratio", "")
    max_ratio, ratio_err = _float(raw_ratio, -1.0)
    if mask_err or ratio_err:
        ctx.out.line(f"Bad argument: {mask_err or ratio_err}.")
        return "FAIL", {"found": 0}
    out_arg = getattr(args, "out", None)
    found = build_diff(
        Path(str(args.before)).expanduser(),
        Path(str(args.after)).expanduser(),
        tol=int(getattr(args, "tol", 0) or 0),
        max_ratio=None if raw_ratio in (None, "") else max_ratio,
        masks=masks,
        out_dir=Path(str(out_arg)).expanduser() if out_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
