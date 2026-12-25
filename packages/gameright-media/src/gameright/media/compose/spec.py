from __future__ import annotations
import json
import shutil
import tempfile
from pathlib import Path
from ..clip import (
    H264, SIZES, ClipError, _font, _run, aspect_box, box_px, caption,
    change_box, export as _export, fit, info, size_of, sbs,
    wipe as _fx_wipe, zoom,
)
from .effects import Run
from .segments import _montage_spec_error, _segment_error, _step_presence_error
from .errors import _number_field_error, _step_caption_error, _step_number_error, _step_text_error
from .compare import _step
from .montage import montage


def spec(path: Path, out: Path, root: Path | None = None) -> list[dict]:
    """Run a JSON edit list; returns one row per step (op, sec). Every
    path (clips, `after`, track .json files) is relative to the spec
    file's folder. Montage keys: join (fade|cut|dip|whip; a segment's
    own "join" overrides it at its seam), title_style (chip|lower),
    hold_end (s), and dict segments (title, sub, sub_size, trim, join,
    callouts, box). Final export {"for": "portrait", "fill":
    "track"|"focus"|"box", "size": "720x900"} crops per segment BEFORE
    callout/title chips, then draws a native end card. Comparison
    producers keep a .comparison.json clean-source recipe; legacy
    segments can supply comparison={before,after,labels,subs,hold,
    sweep,hold_b,zoom,zoom_in}. Paths are relative to the sidecar/spec.
    Both clean legs crop before identity chips; missing legs fail.
    Opaque legacy baked inputs need an explicit recipe, not guessed
    identity/timing. Non-montage annotation-only specs use the same
    crop-first path. The spec file is user-maintained: unreadable JSON,
    or a document of the wrong shape (not an object, no "in" and no
    "montage", "in" not a clip path, "steps"/"montage" not lists of the right entries, a
    numeric step field — start/end/at/dur/sub_size, hold_end, an
    export step's width — not a number, or an export step's width
    under 0; a numeric string is read as
    the number it names; a text step field — a caption's text, a
    lower-third's title/sub — not text; a caption step with no text,
    or a caption range whose end is not after its start; an export
    step's kind outside x/gif/portrait; a step
    missing a key its op reads bare — op itself, a callout's text, a
    hold's at, a lower_third's title, a ba's after — or a montage
    segment without a clip, a segment field of the wrong shape (clip
    not a path, title/sub/movie not text, trim not an [in, out] pair
    of numbers, join outside fade/cut/dip/whip, callouts not a list
    of step objects, box neither X,Y,W,H nor a region name), or a
    montage-level field of the wrong shape (fade not a number, or
    0 or less where an xfade seam would spend it, join
    or title_style outside their sets, titles not a list of text,
    end_card not a [title, sub] pair of text)), refuses with a
    ClipError naming the file instead of a traceback."""
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        raise ClipError(f"spec {path} is not valid JSON") from None
    if not isinstance(d, dict):
        raise ClipError(f"spec {path} is not usable: not a JSON object")
    if "steps" in d and (not isinstance(d["steps"], list)
                         or any(not isinstance(s, dict) for s in d["steps"])):
        raise ClipError(f"spec {path} is not usable: \"steps\" is not a list of objects")
    if "montage" in d and not isinstance(d["montage"], list):
        raise ClipError(f"spec {path} is not usable: \"montage\" is not a list")
    if "montage" not in d and "in" not in d:
        raise ClipError(f"spec {path} is not usable: no \"in\" clip and no \"montage\" list")
    if "in" in d and not isinstance(d["in"], str):
        raise ClipError(f"spec {path} is not usable: \"in\" is {d['in']!r}, not a clip path")
    # The fields the runner coerces bare (a step's start/end in
    # _step, hold's at/dur, a lower-third's sub_size, the montage's
    # hold_end/fade and every segment field montage() consumes) are
    # validated here, at the same load point: a wrong-shaped value
    # refuses instead of escaping _step/montage as a traceback or
    # being silently ignored, and a numeric string is normalized to
    # the float it names (see _number_field_error).
    for k, s in enumerate(d.get("steps", [])):
        err = (
            _step_presence_error(s, f"step {k}")
            or _step_number_error(s, f"step {k}")
            or _step_text_error(s, f"step {k}")
            or _step_caption_error(s, f"step {k}")
        )
        if err:
            raise ClipError(f"spec {path} is not usable: {err}")
    err = _number_field_error(d, "hold_end", "")
    if err:
        raise ClipError(f"spec {path} is not usable: {err}")
    if "montage" in d:
        err = _montage_spec_error(d)
        if err:
            raise ClipError(f"spec {path} is not usable: {err}")
    for m in d.get("montage", []):
        err = _segment_error(m, "a montage segment")
        if err:
            raise ClipError(f"spec {path} is not usable: {err}")
    if "montage" in d and len(d["montage"]) < 2:
        # A montage joins two or more clips: one named clip was a
        # plain re-encode under a PASS, and zero clips died inside
        # montage() as a raw IndexError (round-14 audit F2). The
        # count is checked after the field validation above, so a
        # short list with a wrong-shaped segment still names the
        # segment's own problem first. The single-segment montage()
        # call the native-portrait path makes internally does not
        # come through this load point.
        raise ClipError(
            f"spec {path} is not usable: \"montage\" names "
            f"{len(d['montage'])} clip(s); a montage joins two or more"
        )
    rel = lambda p: p if Path(p).is_absolute() else path.parent / p  # noqa: E731
    font = d.get("font", "")
    run = Run()
    rows, placed = [], []
    steps = list(d.get("steps", []))
    native = steps[-1] if steps and steps[-1].get("op") == "export" and steps[-1].get("for") == "portrait" and steps[-1].get("fill") in ("track", "focus", "box") else None
    native_size = size_of(native.get("size", "x-portrait")) if native else (0, 0)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        if "montage" in d:
            segs = [dict(m, clip=str(rel(m["clip"]))) if isinstance(m, dict) else rel(m) for m in d["montage"]]
            cur = montage(segs, T / "m.mp4", d.get("titles"), d.get("fade", 0.4), tuple(d["end_card"]) if d.get("end_card") else None, font,
                          d.get("join", "fade"), d.get("title_style", "chip"), float(d.get("hold_end", 0.0)), root, path.parent,
                          native_size, native["fill"] if native else "pad", native.get("box") if native else None, native.get("movie", "") if native else "",
                          run=run)
            rows.append({"op": "montage", "sec": info(cur)["sec"]})
        else:
            cur = rel(d["in"])
        if native and "montage" not in d and all(s["op"] in ("callout", "caption", "lower_third") for s in steps[:-1]):
            cur = montage([{"clip": cur, "callouts": steps[:-1], "title": native.get("title", ""), "sub": native.get("sub", "")}], T / "native.mp4", font=font, root=root, base=path.parent,
                          size=native_size, fill=native["fill"], box=native.get("box"), movie=native.get("movie", ""), run=run)
            steps = [native]
        for k, s in enumerate(steps):
            if native is s and ("montage" in d or cur == T / "native.mp4"):
                s = dict(s, fill="pad")  # already composed at native size; never crop the chips or card again

            try:
                cur = _step(s, cur, T / ("s%d.mp4" % k), T, root, font, path.parent, placed, run)
            except ClipError as e:
                raise ClipError("spec step %d: %s" % (k, e)) from None
            rows.append({"op": s["op"], "sec": info(cur)["sec"] if cur.suffix == ".mp4" else None})
        shutil.copy2(cur, out)
    return rows
