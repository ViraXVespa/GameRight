from __future__ import annotations
import importlib
import importlib.util
from pathlib import Path
from gameright.core.found import Found
from .io import _bad_out, _load_image_or_fail, _missing_input, _path, _save_or_fail
from .loader import _load_or_fail


def build_compare(
    before: Path,
    after: Path,
    tol: int,
    max_ratio: float | None,
    heatmap: Path | None,
) -> Found:
    """Pixel diff with imglib.compare's metrics; --max-ratio is the fail gate."""
    if tol < 0:
        return Found(
            lines=[f"--tol must be 0 or more, got {tol}: a negative "
                   "tolerance counts every pixel as changed. "
                   "Nothing was compared."],
            status="FAIL",
            fields={"error": "negative-tol", "tol": tol},
        )
    if max_ratio is not None and max_ratio < 0:
        return Found(
            lines=[f"--max-ratio must be 0 or more, got {max_ratio}: "
                   "a negative limit fails even identical images. "
                   "Nothing was compared."],
            status="FAIL",
            fields={"error": "negative-max-ratio", "max_ratio": max_ratio},
        )
    for path in (before, after):
        gone = _missing_input(path)
        if gone is not None:
            return gone
    _lib, fail = _load_or_fail()
    if fail is not None:
        return fail
    imgio = importlib.import_module("imglib.imgio")
    compare = importlib.import_module("imglib.compare")
    if heatmap is not None:
        bad = _bad_out(heatmap, "Heatmap")
        if bad is not None:
            return bad
    a, fail = _load_image_or_fail(imgio, before)
    if fail is not None:
        return fail
    b, fail = _load_image_or_fail(imgio, after)
    if fail is not None:
        return fail
    res = compare.diff(a, b, tol=tol)
    lines = [
        f"{res['status']}: {res['changed_px']} px changed "
        f"({100.0 * res['ratio']:.2f}%), score {res['score']}, "
        f"max delta {res.get('max_delta', 0)}, mean delta {res.get('mean_delta', 0)}"
    ]
    if res["status"] == "size":
        lines[0] = f"size mismatch: before {res['before']}, after {res['after']}"
    elif res.get("bbox"):
        lines.append(f"changed box {res['bbox']}, {len(res['regions'])} region(s)")
    if heatmap is not None and res["status"] != "size":
        fail = _save_or_fail(imgio, compare.heatmap(a, b, tol=tol), heatmap, "Heatmap")
        if fail is not None:
            return fail
        lines.append(f"heatmap wrote {heatmap}")
    status = "PASS"
    if res["status"] == "size":
        status = "FAIL"
    elif max_ratio is not None and res["ratio"] > max_ratio:
        status = "FAIL"
        lines.append(f"changed share {res['ratio']} is over the --max-ratio limit {max_ratio}")
    return Found(
        lines=lines,
        status=status,
        fields={
            "verdict": res["status"],
            "changed_px": res["changed_px"],
            "ratio": res["ratio"],
            "score": res["score"],
        },
    )


def compare_cmd(ctx) -> tuple[str, dict]:
    found = build_compare(
        Path(str(ctx.args.before)),
        Path(str(ctx.args.after)),
        int(ctx.args.tol),
        getattr(ctx.args, "max_ratio", None),
        _path(getattr(ctx.args, "heatmap", None)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
