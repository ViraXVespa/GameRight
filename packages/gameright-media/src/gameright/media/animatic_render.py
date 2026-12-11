"""ffmpeg rendering for ``gameright media animatic``.

The mechanical half of the assembler: gameright.media.animatic
plans and validates (the timeline, the cue anchors, every refusal),
and this module turns a plan into files — a cover-fitted frame per
panel, one zoompan segment per panel, a white segment per page-turn
flash, a concat, and the sound-design audio mux. Nothing here
decides anything the plan did not already settle; a plan that
reaches this module renders, and a rendering failure is ffmpeg's,
reported through clip's ClipError like every other media op.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .clip import H264, ClipError, _run


def _pil():
    try:
        from PIL import Image
    except ImportError:
        raise ClipError(
            "animatic needs Pillow (the PIL package) to fit the panels to the frame"
        ) from None
    return Image


def cover_frame(src: Path, size: tuple[int, int], dest: Path) -> Path:
    """The panel fitted to the frame the way the novel build did:
    scaled to cover, centre-cropped — never stretched, never
    letterboxed."""
    Image = _pil()
    w, h = size
    with Image.open(src) as im:
        im = im.convert("RGB")
        scale = max(w / im.width, h / im.height)
        fitted = im.resize(
            (max(w, round(im.width * scale)), max(h, round(im.height * scale))),
            Image.Resampling.LANCZOS,
        )
        left, top = (fitted.width - w) // 2, (fitted.height - h) // 2
        fitted.crop((left, top, left + w, top + h)).save(dest)
    return dest


def panel_segment(frame: Path, frames: int, fps: int,
                  size: tuple[int, int], zoom_end: float, dest: Path) -> Path:
    """One panel's hold: a slow push-in from 1.0 to ``zoom_end``
    across the dwell, centred — the novel build's zoompan shape,
    with the end zoom as data. zoom_end == 1.0 is a still hold."""
    w, h = size
    zoom = "1" if zoom_end == 1.0 else f"1+{zoom_end - 1:.6g}*on/{frames}"
    vf = (f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          f":d={frames}:s={w}x{h}:fps={fps}")
    _run(["-loop", "1", "-i", str(frame), "-vf", vf,
          "-frames:v", str(frames), *H264, str(dest)])
    return dest


def flash_segment(frames: int, fps: int, size: tuple[int, int], dest: Path) -> Path:
    """The page-turn gutter-flash: white, for exactly ``frames``."""
    w, h = size
    _run(["-f", "lavfi", "-i", f"color=white:s={w}x{h}:r={fps}",
          "-frames:v", str(frames), *H264, str(dest)])
    return dest


def concat(segments: list[Path], work: Path, dest: Path) -> Path:
    """Hard cuts only: every segment carries the same codec, size
    and rate, so the concat is a stream copy — no re-encode, no
    blend at a seam, ever."""
    lst = work / "concat.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segments), encoding="utf-8")
    _run(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(dest)])
    return dest


def audio_seconds(path: Path) -> float | None:
    """A cue file's duration in seconds, asked of ffprobe; None
    when ffprobe will not answer or finds no duration — the caller
    names the cue unplaced rather than guessing its length."""
    try:
        p = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "json", str(path)],
            capture_output=True, text=True, timeout=30,
        )
        return float(json.loads(p.stdout)["format"]["duration"])
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        return None


def mux_audio(video: Path, placed: list[dict], total: float, dest: Path) -> Path:
    """The cue layout as the film's only audio: silence
    underneath, each placed cue at its anchor with its gain and
    fades. A span cue (the music window) arrives with its duration
    already trimmed to its window by the caller, so the mux treats
    every cue the same — at its anchor, at its level, faded at its
    edges — and a span cue's fades land on the span's edges because
    its trimmed length IS the window."""
    argv = ["-i", str(video)]
    for cue in placed:
        argv += ["-i", str(cue["file"])]
    argv += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    base = len(placed) + 1
    graph = [f"[{base}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS[base]"]
    labels = ["[base]"]
    for i, cue in enumerate(placed):
        dur = cue["duration"]
        chain = f"[{i + 1}:a]atrim=0:{dur:.3f},asetpts=PTS-STARTPTS"
        if cue["gain"] != 1.0:
            chain += f",volume={cue['gain']:.6g}"
        if cue["fade_in"] > 0:
            chain += f",afade=t=in:st=0:d={cue['fade_in']:.3f}"
        if cue["fade_out"] > 0 and dur > cue["fade_out"]:
            chain += (f",afade=t=out:st={dur - cue['fade_out']:.3f}"
                      f":d={cue['fade_out']:.3f}")
        ms = round(cue["start"] * 1000)
        graph.append(f"{chain},adelay={ms}|{ms}[c{i}]")
        labels.append(f"[c{i}]")
    graph.append("".join(labels) + f"amix=inputs={len(labels)}"
                   ":duration=first:normalize=0[a]")
    _run([*argv, "-filter_complex", ";".join(graph),
          "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
          str(dest)])
    return dest


def render(plan: dict, placed: list[dict], work: Path, dest: Path) -> Path:
    """Render a validated plan into ``dest``: segments in plan
    order inside ``work``, concatenated, then the audio mux."""
    size, fps = plan["size"], plan["fps"]
    segments = []
    for i, seg in enumerate(plan["segments"]):
        out = work / f"seg-{i:03d}.mp4"
        if seg["kind"] == "flash":
            flash_segment(seg["frames"], fps, size, out)
        else:
            frame = cover_frame(Path(seg["file"]), size, work / f"frame-{i:03d}.png")
            panel_segment(frame, seg["frames"], fps, size, plan["zoom_end"], out)
        segments.append(out)
    silent = work / "silent.mp4"
    concat(segments, work, silent)
    return mux_audio(silent, placed, plan["total_seconds"], dest)
