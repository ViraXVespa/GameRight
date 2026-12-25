from __future__ import annotations
import json
import shutil
from pathlib import Path
from gameright.core.found import Found, _clip, _missing_root, _rel, _root
from .. import pngimg
from ..driver import (
    _absent_ref_notes,
    _ensure_imported,
    _log_dir,
    _preflight,
    _run_godot,
    _write_run_log,
)
from ..flows import _cfg_from_flow, _flows_by_name, flow_header_error, load_flow
from ..images import _bad_png_out
from ..imgops import _downscale_exact, _paste, crop_region
from ..parse import _float, _int


def stitch_full_map(tiles_dir: Path, png: Path, max_px: int, keep: bool) -> dict:
    """Stitch a sweep's tiles into one map PNG (the demo's stitch).

    Reads tiles_dir/sweep.json (ppu, sinp, tile size, crop margins,
    floor extent, per-tile world positions) and tiles_dir/tiles/*.png.
    Returns the run's facts, including seam quality between neighbours.
    Raises ValueError with a plain message on a bad sweep.
    """
    meta_path = tiles_dir / "sweep.json"
    if not meta_path.is_file():
        raise ValueError(f"no sweep.json in {tiles_dir}: the game's sweep op did not run")
    import math

    d = json.loads(meta_path.read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise ValueError(f"sweep.json in {tiles_dir} is not a JSON object: "
                         "the game's sweep op writes its facts as one")
    missing = [k for k in ("ppu", "sinp", "tile_w", "tile_h", "crop_x",
                           "crop_y", "w", "h", "x0", "z0", "cols", "rows",
                           "tiles") if k not in d]
    if missing:
        raise ValueError(
            f"sweep.json in {tiles_dir} is missing "
            f"{', '.join(repr(k) for k in missing)}: the sweep looks "
            "stale or partial; re-run the game's sweep op")
    if not isinstance(d["tiles"], list) or any(
            not isinstance(t, dict)
            or any(k not in t for k in ("px", "pz", "ux", "uy", "file", "r", "c"))
            for t in d["tiles"]):
        raise ValueError(
            f"sweep.json in {tiles_dir} has a tile entry missing one of "
            "px, pz, ux, uy, file, r, c: the sweep looks stale or "
            "partial; re-run the game's sweep op")
    ppu, sp = d["ppu"], d["sinp"]
    tw, th, mx, my = d["tile_w"], d["tile_h"], d["crop_x"], d["crop_y"]
    cw, ch = math.ceil(d["w"] * ppu), math.ceil(d["h"] * sp * ppu)
    f = 1
    while max_px > 0 and max(cw, ch) // f > max_px:
        f *= 2
    out_w, out_h = -(-cw // f), -(-ch // f)
    canvas = bytearray(bytes((10, 10, 10, 255)) * (out_w * out_h))
    place: dict[tuple[int, int], tuple[int, int, Path]] = {}
    resid = 0.0
    for t in d["tiles"]:
        fx = (t["px"] - d["x0"]) * ppu - t["ux"]
        fy = (t["pz"] - d["z0"]) * sp * ppu - t["uy"]
        resid = max(resid, abs(fx - round(fx)), abs(fy - round(fy)))
        ox, oy = round(fx), round(fy)
        tile_path = tiles_dir / "tiles" / t["file"]
        place[(t["r"], t["c"])] = (ox, oy, tile_path)
        left = 0 if t["c"] == 0 else mx
        right = tw if t["c"] == d["cols"] - 1 else tw - mx
        top = 0 if t["r"] == 0 else my
        bot = th if t["r"] == d["rows"] - 1 else th - my
        try:
            tile = pngimg.read(tile_path)
        except pngimg.PngError as exc:
            raise ValueError(f"tile {t['file']} is not readable: {exc}") from exc
        piece = crop_region(tile, (left, top, right - left, bot - top))
        if f > 1:
            piece = _downscale_exact(piece, f)
        _paste(canvas, out_w, piece, (ox + left) // f, (oy + top) // f, alpha=False)
    # Seam quality: mean |delta| over the overlap strip of each
    # neighbour pair, and how many pixels moved by more than 24.
    means: list[float] = []
    bad_px = 0
    cache: dict[Path, pngimg.Image] = {}

    def tile_at(p: Path) -> pngimg.Image:
        if p not in cache:
            cache[p] = pngimg.read(p)
        return cache[p]

    for (r, c), (ox, oy, fa) in place.items():
        for dr, dc in ((0, 1), (1, 0)):
            nb = place.get((r + dr, c + dc))
            if nb is None:
                continue
            x0, y0 = max(ox, nb[0]), max(oy, nb[1])
            x1, y1 = min(ox, nb[0]) + tw, min(oy, nb[1]) + th
            if dc:
                x0, x1 = max(x0, ox + tw - mx - 32), min(x1, ox + tw - mx + 32)
            else:
                y0, y1 = max(y0, oy + th - my - 32), min(y1, oy + th - my + 32)
            if x1 <= x0 or y1 <= y0:
                continue
            ia, ib = tile_at(fa), tile_at(nb[2])
            total = 0
            count = 0
            pair_bad = 0
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    pa = ia.pixel(xx - ox, yy - oy)
                    pb = ib.pixel(xx - nb[0], yy - nb[1])
                    delta = max(abs(pa[k] - pb[k]) for k in range(3))
                    total += delta
                    count += 1
                    if delta > 24:
                        pair_bad += 1
            if count:
                means.append(total / count)
                bad_px += pair_bad
    png.parent.mkdir(parents=True, exist_ok=True)
    pngimg.write(png, pngimg.Image(out_w, out_h, bytes(canvas)))
    if not keep:
        shutil.rmtree(tiles_dir, ignore_errors=True)
    return {
        "tiles": len(d["tiles"]), "full": (cw, ch), "out": (out_w, out_h),
        "ppu": ppu, "reduce": f, "offset_resid": round(resid, 3),
        "seam_pairs": len(means),
        "seam_mean_diff": round(sum(means) / max(1, len(means)), 3),
        "seam_worst_pair": round(max(means, default=0.0), 3),
        "seam_pairs_over_4": sum(1 for m in means if m > 4),
        "seam_bad_px": bad_px,
    }


def fullmap(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    binary, blocked = _preflight(root, str(getattr(args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    seed_arg = getattr(args, "seed", None)
    if seed_arg is not None and int(seed_arg) < 1:
        # max(1, ...) silently relabelled --seed -5 as seed 1 (the
        # capture refusal is the model): refuse instead.
        ctx.out.line(f"Bad --seed: {seed_arg} is not a positive whole number. Seeds are 1-based.")
        return "FAIL", {"found": 0}
    seed = int(seed_arg) if seed_arg is not None else 42
    floor_arg = getattr(args, "floor", None)
    if floor_arg is not None and int(floor_arg) < 1:
        ctx.out.line(f"Bad --floor: {floor_arg} is not a positive whole number. Floors are 1-based.")
        return "FAIL", {"found": 0}
    floor_n = int(floor_arg) if floor_arg is not None else 1
    zoom_v, zoom_err = _float(getattr(args, "zoom", ""), 1.0)
    if zoom_err:
        # A bad --zoom is a refusal: FAIL, like this command's bad
        # --seed/--floor refusals above. (Round-17 audit F1.)
        ctx.out.line(f"Bad --zoom: {zoom_err}.")
        return "FAIL", {"found": 0}
    max_px = int(getattr(args, "max_px", 8192) or 0)
    keep = bool(getattr(args, "keep_tiles", False))
    log_dir = _log_dir(ctx, root)
    stem = f"fullmap-s{seed}-f{floor_n}"
    out_arg = getattr(args, "out", None)
    out_png = Path(str(out_arg)).expanduser() if out_arg else log_dir / f"{stem}.png"
    if not out_png.is_absolute():
        out_png = root / out_png
    bad_out = _bad_png_out(out_png)
    if bad_out is not None:
        ctx.out.extend(bad_out.lines)
        return bad_out.status, bad_out.fields
    tiles = out_png.parent / f"{stem}-tiles"
    try:
        tiles.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        # An output folder that cannot be created is a write
        # refusal: FAIL, like the img group's unwritable-out
        # refusals. (Round-17 audit F1.)
        ctx.out.line(f"Could not create the tiles folder {tiles}: {exc.strerror or exc}.")
        return "FAIL", {"found": 0}
    flow = {
        "name": "full-map", "scene": "dungeon", "seed": seed, "floor": floor_n,
        "zoom": zoom_v, "hud": 0, "settle_ms": 0, "fixed_fps": 60,
        "steps": [{"op": "sweep"}],
    }
    flow_path = tiles / "full-map-flow.json"
    flow_path.write_text(json.dumps(flow, indent=1) + "\n", encoding="utf-8")
    cfg = _cfg_from_flow(flow)
    cfg.steps = str(flow_path)
    cfg.frames_dir = str(tiles)
    timeout = max(int(getattr(args, "timeout", 900) or 900), 900)
    _ensure_imported(root, binary, timeout)
    ref_notes = _absent_ref_notes(root)
    outcome = _run_godot(root, binary, tiles / "last.png", cfg, timeout)
    lines = [f"# shot fullmap: seed={seed} floor={floor_n}"]
    lines += ref_notes
    lines += outcome.lines
    if outcome.status != "PASS":
        ctx.out.extend(lines)
        return outcome.status, dict(outcome.fields)
    try:
        facts = stitch_full_map(tiles, out_png, max_px, keep)
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        lines.append(f"stitch failed: {exc}")
        ctx.out.extend(lines)
        return "FAIL", {"found": 1}
    lines.append(
        f"map: {_rel(root, out_png)} size={facts['out'][0]}x{facts['out'][1]} "
        f"(full {facts['full'][0]}x{facts['full'][1]}, reduce {facts['reduce']}x, "
        f"tiles={facts['tiles']}, ppu={facts['ppu']})"
    )
    lines.append(
        f"seams: pairs={facts['seam_pairs']} mean_diff={facts['seam_mean_diff']} "
        f"worst={facts['seam_worst_pair']} over_4={facts['seam_pairs_over_4']} "
        f"bad_px={facts['seam_bad_px']} offset_resid={facts['offset_resid']}"
    )
    ctx.out.extend(lines)
    fields = {"out": str(out_png), "tiles": facts["tiles"],
              "seam_bad_px": facts["seam_bad_px"], "found": 1}
    log_file = _write_run_log(root, log_dir, lines, "PASS", fields)
    ctx.out.line(f"run log: {_rel(root, log_file)} (read it back with `gameright look summary shots`)")
    return "PASS", fields
