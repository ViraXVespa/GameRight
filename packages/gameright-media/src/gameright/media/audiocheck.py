"""``gameright media audiocheck``: proof that a delivered file's
audio sits where its picture says it must.

The Video B production proved its strike coincidence — the
music's attack landing inside the frame the picture promised —
with a hand-rolled script run against the DELIVERED file, because
a build's intention is not evidence about the file that shipped.
Issue #384 gives that verifier a home; the method is the
production's: locally normalised cross-correlation against a
template window cut from the source (the engine is
audiocheck_corr), the attack peak's position in a named window,
RMS continuity windows, and the fade's slope.

``--window S,E`` cuts the template from SOURCE; the search runs
around the expected position (--expect, defaulting to the
window's start; --search is its half-width). Verdicts are plain
words with the numbers in them: the offset passes inside
--tolerance ms at a correlation at or above --min-ncc (below
that floor there is no match); --peak S,E with --frame N asks
whether the window's loudest sample lands in frame N at --fps;
the RMS windows pass unless an interior window is digital
silence in an otherwise loud file (a dropout); --fade START
asks the closing fade to fall.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
from array import array
from pathlib import Path

from gameright.core.found import Found

from .audiocheck_corr import measure_offset, rms_window
from .clip import ClipError

SILENCE = 1e-4


def _probe(path: Path) -> tuple[int, float]:
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=sample_rate:format=duration",
         "-of", "json", str(path)], capture_output=True, text=True)
    if p.returncode != 0:
        raise ClipError(f"ffprobe failed on {path}")
    try:
        d = json.loads(p.stdout)
        rate = int(d["streams"][0]["sample_rate"])
        sec = float((d.get("format") or {}).get("duration") or 0)
    except (ValueError, KeyError, IndexError, TypeError):
        raise ClipError(f"ffprobe found no audio stream in {path}") from None
    if rate <= 0:
        raise ClipError(f"ffprobe reported a bad sample rate in {path}")
    return rate, sec


def _decode(path: Path, rate: int, start: float = 0.0,
            dur: float | None = None) -> array:
    cmd = ["ffmpeg", "-v", "error"]
    if start:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", str(rate),
            "-f", "f32le"]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    p = subprocess.run(cmd + ["-"], capture_output=True)
    if p.returncode != 0:
        err = p.stderr.decode(errors="replace").strip().splitlines()
        raise ClipError(f"ffmpeg could not decode the audio of {path}: "
                        f"{err[0] if err else 'no error output'}")
    out = array("f")
    out.frombytes(p.stdout[: len(p.stdout) // 4 * 4])
    return out


def _pair(text: str, what: str) -> tuple[float, float]:
    parts = str(text or "").split(",")
    try:
        a, b = float(parts[0]), float(parts[1])
    except (ValueError, IndexError):
        raise ClipError(f"{what} must be START,END in seconds, "
                        f"got {text!r}") from None
    if b <= a:
        raise ClipError(f"{what} must end after it starts, got {text!r}")
    return a, b


def build_audiocheck(delivered: Path, source: Path, window: str,
                     expect: float | None, search: float, tol_ms: float,
                     min_ncc: float, peak: str, frame: int | None,
                     fps: float, fade: float | None) -> Found:
    def bad(msg: str) -> Found:
        return Found(lines=[msg], status="FAIL",
                     fields={"problems": 1, "found": 0})

    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        return bad("ffmpeg and ffprobe are not on PATH; audiocheck "
                   "cannot run without them")
    for label, path in (("Delivered file", delivered),
                        ("Source", source)):
        if not path.is_file():
            return bad(f"{label} not found: {path}. Nothing was checked.")
    try:
        w0, w1 = _pair(window, "--window")
        rate, src_sec = _probe(source)
        if w1 > src_sec + 0.05:
            raise ClipError(f"--window {window} runs past the source's "
                            f"end ({src_sec:.3f}s)")
        rate = rate if rate <= 48000 else 44100
        _probe(delivered)
        fin = _decode(delivered, rate)
        fin_sec = len(fin) / rate
        expect_sec = w0 if expect is None else expect
        if expect_sec < 0 or expect_sec >= fin_sec:
            raise ClipError(f"the expected position {expect_sec:.3f}s "
                            f"is outside the delivered audio "
                            f"({fin_sec:.3f}s)")
        if frame is not None and not peak:
            raise ClipError("--frame needs --peak: it names the frame "
                            "the peak window's attack must land in")
        pk = _pair(peak, "--peak") if peak else None
        if pk and pk[1] > fin_sec + 0.05:
            raise ClipError(f"--peak {peak} runs past the end of the "
                            f"delivered audio ({fin_sec:.3f}s)")
        tpl = _decode(source, rate, w0, w1 - w0)
    except ClipError as exc:
        return bad(str(exc))
    if len(tpl) < rate // 20:
        return bad(f"the template window {window} decoded to {len(tpl)} "
                   f"samples; too short to correlate")
    if len(tpl) >= len(fin):
        return bad("the template is as long as the delivered audio; "
                   "there is nothing to search")
    lines = [f"audiocheck {delivered} against {source} "
             f"(template {w0:.2f}-{w1:.2f}s at {rate} Hz)"]
    fields: dict = {"problems": 0, "found": 0}
    problems = 0

    def verdict(ok: bool) -> str:
        nonlocal problems
        fields["found"] += 1
        if not ok:
            problems += 1
        return "PASS" if ok else "FAIL"

    best, ncc = measure_offset(fin, tpl, round(expect_sec * rate),
                               round(search * rate))
    found_sec = best / rate
    offset_ms = (found_sec - expect_sec) * 1000
    fields.update({"offset_ms": round(offset_ms, 2), "ncc": round(ncc, 4),
                   "expect_sec": round(expect_sec, 3),
                   "found_sec": round(found_sec, 3)})
    if ncc < min_ncc:
        lines.append(f"offset: FAIL — no convincing match: best NCC "
                     f"{ncc:.3f} in the search window, under the "
                     f"{min_ncc:.2f} floor; the delivered audio does "
                     f"not carry the template there")
        verdict(False)
    else:
        ok = abs(offset_ms) <= tol_ms
        lines.append(f"offset: {verdict(ok)} — template at "
                     f"{found_sec:.5f}s, {offset_ms:+.2f} ms from the "
                     f"expected {expect_sec:.3f}s (±{tol_ms:.1f} ms), "
                     f"NCC {ncc:.4f}")
    if pk is not None:
        a, b = round(pk[0] * rate), round(pk[1] * rate)
        seg = fin[a:b]
        peak_sec = (a + max(range(len(seg)),
                            key=lambda i: abs(seg[i]))) / rate
        fields["peak_sec"] = round(peak_sec, 5)
        if frame is None:
            lines.append(f"peak: loudest sample in {pk[0]:.2f}-"
                         f"{pk[1]:.2f}s at {peak_sec:.5f}s "
                         f"(no frame expectation given)")
            verdict(True)
        else:
            landed = math.floor(peak_sec * fps + 1e-9)
            fields["peak_frame"] = landed
            lines.append(f"peak: {verdict(landed == frame)} — loudest "
                         f"sample in {pk[0]:.2f}-{pk[1]:.2f}s at "
                         f"{peak_sec:.5f}s, frame {landed} at {fps:g} fps "
                         f"(expected frame {frame})")
    width = max(1, round(0.5 * rate))
    table, vals = [], []
    for i in range(7):
        at = round(i * (len(fin) - width) / 6)
        val = rms_window(fin, at, width)
        vals.append(val)
        table.append(f"{at / rate:.1f}s {val:.3f}")
    fields["rms"] = [round(v, 4) for v in vals]
    loud = sorted(vals)[3] > 0.003
    drops = [table[i] for i in range(1, len(vals) - 1)
             if loud and vals[i] < SILENCE]
    lines.append(f"RMS 0.5s windows: {', '.join(table)}")
    lines.append(f"continuity: {verdict(not drops)} — "
                 + (f"silent interior window(s) at {', '.join(drops)} "
                    f"(a dropout)" if drops
                    else "no silent interior window"))
    if fade is not None:
        fw = max(1, round(0.1 * rate))
        spots = [fade, (fade + fin_sec) / 2, fin_sec - 0.1]
        fvals = [rms_window(fin, round(t * rate), fw) for t in spots]
        fields["fade_rms"] = [round(v, 4) for v in fvals]
        down = all(x > y for x, y in zip(fvals, fvals[1:]))
        lines.append(f"fade: {verdict(down)} — RMS {fade:.1f}s to the "
                     f"end: {', '.join(f'{v:.3f}' for v in fvals)}"
                     + (" (falling)" if down else " (not falling)"))
    fields["problems"] = problems
    return Found(lines=lines, status="FAIL" if problems else "PASS",
                 fields=fields)


def audiocheck(ctx) -> tuple[str, dict]:
    a = ctx.args

    def num(name: str, default: float) -> float:
        val = getattr(a, name, None)
        return default if val is None else float(val)

    found = build_audiocheck(
        Path(str(getattr(a, "file", "") or "")),
        Path(str(getattr(a, "source", "") or "")),
        str(getattr(a, "window", "") or ""), getattr(a, "expect", None),
        num("search", 0.30), num("tolerance", 10.0), num("min_ncc", 0.80),
        str(getattr(a, "peak", "") or ""), getattr(a, "frame", None),
        num("fps", 30.0), getattr(a, "fade", None))
    ctx.out.extend(found.lines)
    return found.status, found.fields
