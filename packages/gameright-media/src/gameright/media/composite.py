"""``gameright media composite``: panel composition as a pipeline
of record — the Video A novel build's method (issue #387),
generalised. One locked master plate per setting, generated and
approved once; every subject a keyed layer placed at its record
size (composite_plan reads the canon from the subject's DD
record); shadows from the layers' own silhouettes; then, as a
distinct final stage, the polish: a polished redraw used only as
a light map over the flat (the shade transfer), so its geometry
can never enter the frame. The build writes a record of itself,
and the frame it delivers is verified against that record before
the result may PASS (composite_check). ``RECORD --verify FINAL``
re-runs that re-check standalone — the standing answer to an
external polish pass: hand it the polished file and the build
record, and it measures the file against the record, writing
nothing. The pixel work lives in composite_stage, the spec in
composite_plan.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from gameright.core.found import Found, _rel, _root

from .clip import ClipError
from .composite_check import _centroid, shade_predict, verify
from .composite_plan import plan_composite
from .composite_stage import canvas_of, load, pil, stage

SCHEMA = "gameright.composite/1"


def _footprints(masks, placed) -> list[dict]:
    rows = []
    for i, (lay, rgb, alpha) in enumerate(placed):
        foot = masks.point(lambda p, i=i: 255 if p == i + 1 else 0)
        box = foot.getbbox()
        cx, cy = _centroid(foot.crop(box)) if box else (0.0, 0.0)
        rows.append({
            "id": lay["id"], "image": lay["image"].name,
            "record": lay["record"].name if lay["record"] else None,
            "size_source": lay["source"], "height": lay["rect"][3],
            "rect": lay["rect"], "ground": lay["ground"],
            "contact": lay["contact"],
            "footprint": {
                "count": foot.histogram()[255] if box else 0,
                "box": [box[0], box[1], box[2] - box[0], box[3] - box[1]]
                if box else [0, 0, 0, 0],
                "centroid": [round(cx + box[0], 1), round(cy + box[1], 1)]
                if box else [0, 0]}})
    return rows


def build_composite(root: Path, spec_path: Path,
                    out: Path | None) -> Found:
    try:
        plan = plan_composite(spec_path)
        plate, flat, masks, placed = stage(plan)
        final = flat
        if plan["polish"] is not None:
            polish, _ = load(plan["polish"], "polish image")
            final = shade_predict(flat, polish, 0.55, 1.12)
    except ClipError as exc:
        return Found(lines=[str(exc)], status="FAIL",
                     fields={"problems": 1, "found": 0})
    if out is not None:
        stem = out
    elif plan["out"]:
        stem = plan["base"] / plan["out"]
    else:
        stem = root / "_logs" / "composite" / spec_path.stem
    stem.parent.mkdir(parents=True, exist_ok=True)
    names = {"flat": f"{stem.name}-flat.png", "final": f"{stem.name}.png",
             "masks": f"{stem.name}-masks.png",
             "record": f"{stem.name}.composite.json"}
    paths = {k: stem.parent / v for k, v in names.items()}
    layers = _footprints(masks, placed)
    record = {"schema": SCHEMA, "canvas": list(plate.size),
              "crop": plan["crop"], "scale": plan["scale"],
              "plate": {"path": os.path.relpath(plan["plate"],
                                                stem.parent),
                        "sha256": hashlib.sha256(
                            plan["plate"].read_bytes()).hexdigest()},
              "flat": {"path": names["flat"], "sha256": ""},
              "masks": {"path": names["masks"]},
              "final": {"path": names["final"]}, "layers": layers}
    parts = []

    def staged(name: str) -> Path:
        return stem.parent / f".{name}.part"

    flat_part = staged(names["flat"])
    flat.save(flat_part, format="PNG")
    parts.append((flat_part, paths["flat"]))
    record["flat"]["sha256"] = hashlib.sha256(
        flat_part.read_bytes()).hexdigest()
    lines, problems, fields = verify(record, plate, flat, masks, final)
    for key, img in (("final", final), ("masks", masks)):
        part = staged(names[key])
        img.save(part, format="PNG")
        parts.append((part, paths[key]))
    rec_part = staged(names["record"])
    rec_part.write_text(json.dumps(record, indent=1), encoding="utf-8")
    parts.append((rec_part, paths["record"]))
    for part, dest in parts:
        os.replace(part, dest)
    head = [f"composite {spec_path.name} on plate {plan['plate'].name} "
            f"-> canvas {plate.width}x{plate.height}"]
    head += [f"layer {row['id']}: {row['height']}px from "
             f"{row['size_source']} at x={row['rect'][0]}, "
             f"ground={row['ground']:g}" for row in layers]
    head += [f"flat -> {_rel(root, paths['flat'])}",
             f"final -> {_rel(root, paths['final'])}"
             + (" (shade transfer over the flat)"
                if plan["polish"] is not None else " (the flat itself)"),
             f"record -> {_rel(root, paths['record'])}"]
    fields.update({"canvas": list(plate.size), "layers": layers,
                   "flat": _rel(root, paths["flat"]),
                   "final": _rel(root, paths["final"]),
                   "record": _rel(root, paths["record"])})
    return Found(lines=head + lines,
                 status="FAIL" if problems else "PASS", fields=fields)


def verify_files(record_path: Path, image_path: Path) -> Found:
    """The standalone re-check: an image measured against a build
    record, writing nothing."""
    fail = {"problems": 1, "found": 0}

    def bad(msg: str) -> Found:
        return Found(lines=[msg], status="FAIL", fields=fail)

    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return bad(f"build record {record_path} could not be read ({exc})")
    if not isinstance(record, dict) or record.get("schema") != SCHEMA \
            or not all(k in record for k in
                       ("canvas", "layers", "plate", "flat", "masks")):
        return bad(f"{record_path} is not a composite build record "
                   f"(schema {SCHEMA})")
    base = record_path.resolve().parent

    def resolve(row: dict) -> Path:
        path = Path(row["path"])
        return path if path.is_absolute() else base / path

    for label, row in (("plate", record["plate"]),
                       ("flat", record["flat"])):
        path = resolve(row)
        if not path.is_file():
            return bad(f"the {label} of record is gone: {path}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            return bad(f"the {label} on disk is not the {label} of "
                       f"record: {path} hashes differently from the "
                       "build that wrote the record")
    try:
        Image, *_ = pil()
        plate = canvas_of(resolve(record["plate"]), record.get("crop"),
                          record.get("scale", 1))
        with Image.open(resolve(record["flat"])) as img:
            flat = img.convert("RGB")
        with Image.open(resolve(record["masks"])) as img:
            masks = img.convert("L")
        final, _ = load(image_path, "frame under check")
    except ClipError as exc:
        return bad(str(exc))
    lines, problems, fields = verify(record, plate, flat, masks, final)
    head = [f"composite re-check: {image_path} against "
            f"{record_path.name}"]
    return Found(lines=head + lines,
                 status="FAIL" if problems else "PASS", fields=fields)


def composite(ctx) -> tuple[str, dict]:
    a = ctx.args
    root = _root(ctx)
    verify_at = str(getattr(a, "verify", "") or "")
    spec = str(getattr(a, "spec", "") or "")
    if not spec:
        return _fail(ctx, "name a composition spec to build, or a "
                          "build record with --verify IMAGE to "
                          "re-check a finished frame")
    if verify_at:
        found = verify_files(Path(spec), Path(verify_at))
    else:
        given = str(getattr(a, "out", "") or "")
        found = build_composite(root, Path(spec),
                                Path(given) if given else None)
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _fail(ctx, msg: str) -> tuple[str, dict]:
    ctx.out.append(msg)
    return "FAIL", {"problems": 1, "found": 0}
