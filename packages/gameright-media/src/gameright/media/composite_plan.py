"""The composite plan: ``gameright.media.composite``'s inputs, laid
out. A composition spec is data — the locked plate, the layers,
their sizes and placements, the sun, the optional polish source —
validated here, in plain words, before anything is keyed or written
(the animatic plan's discipline).

Sizes come from records, never from the frame. A layer may name a
DepthDriver subject document (the ``dd.export/1`` shape DD's own
export writes): its ``draw_scale`` is the size canon — a number
stages the keyed layer at its natural height times the scale; the
word ``"exempt"`` is DD's own scale exemption (the form fixed, the
scale the scene's to choose), and then the spec must name the
height itself, as must a layer with no record. A spec height *and*
a numeric draw_scale is two sources for one fact, and refuses.
"""
from __future__ import annotations

import json
from pathlib import Path

from .clip import ClipError

_TOP = {"plate", "crop", "scale", "sun", "shadows", "polish", "out", "layers"}
_LAYER = {"id", "image", "record", "height", "key", "x", "ground", "contact"}
_SUN = {"shear", "squash", "strength"}
SUN_DEFAULT = {"shear": 0.45, "squash": 0.35, "strength": 0.42}

def _unknown(data: dict, allowed: set, what: str) -> None:
    for key in data:
        if key not in allowed:
            raise ClipError(f"{what} names unknown key {key!r} (it carries "
                            f"{', '.join(sorted(allowed))}). "
                            "Nothing was written.")



def _load_json(path: Path, what: str):
    if not path.is_file():
        raise ClipError(f"{what} not found: {path}. Nothing was written.")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ClipError(f"{what} {path} could not be read as JSON ({exc}). "
                        "Nothing was written.") from None


def _num(value: object, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ClipError(f"{what} is {value!r}, not a number. Nothing was written.")
    return float(value)


def _rel(base: Path, ref: object, what: str) -> Path:
    if not isinstance(ref, str) or not ref:
        raise ClipError(f"{what} is {ref!r}, not a file path. "
                        "Nothing was written.")
    path = Path(ref).expanduser()
    return path if path.is_absolute() else base / path


def read_record(path: Path) -> tuple[str, float | None]:
    """A DD subject document's size canon: ("record", scale), or
    ("exempt", None) when the record declares the exemption."""
    doc = _load_json(path, "subject record")
    if not isinstance(doc, dict):
        raise ClipError(f"subject record {path} is not usable: not a JSON "
                        "object (a dd.export/1 subject document). "
                        "Nothing was written.")
    scale = doc.get("draw_scale", 1)
    if scale == "exempt":
        return "exempt", None
    if isinstance(scale, bool) or not isinstance(scale, (int, float)) \
            or scale <= 0:
        raise ClipError(f"subject record {path} is not usable: its "
                        f"draw_scale is {scale!r}, not a positive number "
                        "or \"exempt\". Nothing was written.")
    return "record", float(scale)


def _layer(raw: object, base: Path, seen: set[str]) -> dict:
    if not isinstance(raw, dict):
        raise ClipError(f"a layer is {raw!r}, not an object. "
                        "Nothing was written.")
    _unknown(raw, _LAYER, "a layer")
    image = _rel(base, raw.get("image"), "a layer's \"image\"")
    if not image.is_file():
        raise ClipError(f"layer image not found: {image}. "
                        "Nothing was written.")
    lid = raw.get("id", image.stem)
    if not isinstance(lid, str) or not lid:
        raise ClipError(f"a layer's \"id\" is {lid!r}, not a name. "
                        "Nothing was written.")
    if lid in seen:
        raise ClipError(f"layer id {lid!r} appears twice; the build record "
                        "keys on the id, so a repeat is ambiguous. "
                        "Nothing was written.")
    seen.add(lid)
    height = raw.get("height")
    if height is not None:
        height = _num(height, f"layer {lid}'s \"height\"")
        if height <= 0:
            raise ClipError(f"layer {lid}'s \"height\" is {height:g}: a "
                            "staged height is a positive number of pixels. "
                            "Nothing was written.")
    record_path, source, scale = None, "spec", None
    if raw.get("record") is not None:
        record_path = _rel(base, raw["record"], f"layer {lid}'s \"record\"")
        kind, scale = read_record(record_path)
        if kind == "exempt":
            source = "spec (record exempt)"
            if height is None:
                raise ClipError(
                    f"layer {lid}'s record declares the scale exemption, so "
                    "the scene chooses the size: name \"height\" in the "
                    "spec. Nothing was written.")
        else:
            source = "record"
            if height is not None:
                raise ClipError(
                    f"layer {lid} names a spec height and its record fixes "
                    f"draw_scale {scale:g}: one source for a size, never "
                    "both. Nothing was written.")
    elif height is None:
        raise ClipError(f"layer {lid} names no record and no \"height\": its "
                        "size comes from its subject record or the spec — "
                        "never off the frame it lands in. "
                        "Nothing was written.")
    key = raw.get("key", "auto")
    if key not in ("auto", "green", "alpha"):
        raise ClipError(f"layer {lid}'s \"key\" is {key!r}, not auto, "
                        "green or alpha. Nothing was written.")
    contact = _num(raw.get("contact", 1.0), f"layer {lid}'s \"contact\"")
    if not 0 < contact <= 1:
        raise ClipError(f"layer {lid}'s \"contact\" is {contact:g}: the share "
                        "of the layer above its ground line, over 0 and at "
                        "most 1. Nothing was written.")
    return {
        "id": lid, "image": image, "record": record_path,
        "source": source, "draw_scale": scale, "height": height,
        "key": key, "contact": contact,
        "x": _num(raw.get("x"), f"layer {lid}'s \"x\""),
        "ground": _num(raw.get("ground"), f"layer {lid}'s \"ground\""),
    }


def plan_composite(spec_path: Path) -> dict:
    """Load and validate a composition spec. Raises ClipError — in
    plain words, before anything renders — on every refusal."""
    data = _load_json(spec_path, "composition spec")
    if not isinstance(data, dict):
        raise ClipError(f"composition spec {spec_path} is not usable: not a "
                        "JSON object. Nothing was written.")
    _unknown(data, _TOP, "the spec")
    base = spec_path.resolve().parent
    plate = _rel(base, data.get("plate"), "the spec's \"plate\"")
    if not plate.is_file():
        raise ClipError(f"master plate not found: {plate}. "
                        "Nothing was written.")
    crop = data.get("crop")
    if crop is not None:
        if not isinstance(crop, list) or len(crop) != 4:
            raise ClipError("the spec's \"crop\" is not [x0, y0, x1, y1] "
                            "in plate fractions. Nothing was written.")
        crop = [_num(v, "a crop fraction") for v in crop]
        if not (0 <= crop[0] < crop[2] <= 1 and 0 <= crop[1] < crop[3] <= 1):
            raise ClipError(f"the spec's \"crop\" is {crop}: fractions run 0 "
                            "to 1, x0 before x1, y0 before y1. "
                            "Nothing was written.")
    scale = _num(data.get("scale", 1), "the spec's \"scale\"")
    if scale < 1:
        raise ClipError(f"the spec's \"scale\" is {scale:g}: the canvas "
                        "is the crop at 1x or larger, never shrunk. "
                        "Nothing was written.")
    sun = dict(SUN_DEFAULT)
    if data.get("sun") is not None:
        if not isinstance(data["sun"], dict):
            raise ClipError("the spec's \"sun\" is not an object. "
                            "Nothing was written.")
        for key, value in data["sun"].items():
            if key not in _SUN:
                raise ClipError(f"the sun names unknown key {key!r}. "
                                "Nothing was written.")
            sun[key] = _num(value, f"the sun's \"{key}\"")
        if not 0 < sun["squash"] <= 1 or not 0 <= sun["strength"] <= 1:
            raise ClipError("the sun's squash runs over 0 to 1 and its "
                            "strength 0 to 1. Nothing was written.")
    shadows = data.get("shadows", True)
    if not isinstance(shadows, bool):
        raise ClipError("the spec's \"shadows\" is not true or false. "
                        "Nothing was written.")
    polish = None
    if data.get("polish") is not None:
        polish = _rel(base, data["polish"], "the spec's \"polish\"")
        if not polish.is_file():
            raise ClipError(f"polish image not found: {polish}. "
                            "Nothing was written.")
    raw_layers = data.get("layers")
    if not isinstance(raw_layers, list) or not raw_layers:
        raise ClipError("the spec names no layers: a composite of the bare "
                        "plate is not a composition. Nothing was written.")
    seen: set[str] = set()
    layers = [_layer(raw, base, seen) for raw in raw_layers]
    out = data.get("out")
    if out is not None and not isinstance(out, str):
        raise ClipError("the spec's \"out\" is not a name. "
                        "Nothing was written.")
    return {"spec": spec_path, "base": base, "plate": plate, "crop": crop,
            "scale": scale, "sun": sun, "shadows": shadows,
            "polish": polish, "out": out, "layers": layers}
