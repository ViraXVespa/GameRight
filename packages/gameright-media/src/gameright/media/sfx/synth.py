from __future__ import annotations
import io
import math
import struct
import wave
from pathlib import Path


SR = 22050


DEFAULT_SPEC = "tools/data/sfx-cues.json"


DEFAULT_OUT_DIR = "assets/audio"


MAX_LISTED = 8


def sine(freq: float, dur: float, vol: float = 0.35, decay: bool = True, power: float = 1.0) -> list[float]:
    """Sine with envelope (1 - t/dur) ** power."""
    n = int(SR * dur)
    out = []
    for i in range(n):
        t = i / SR
        env = (1.0 - t / dur) ** power if decay else 1.0
        out.append(vol * env * math.sin(2 * math.pi * freq * t))
    return out


def noise(dur: float, vol: float = 0.2, seed: float = 1) -> list[float]:
    """LCG noise with a linear fade. The seed arithmetic is the demo's,
    floats and all — int-ifying it would change the stream."""
    n = int(SR * dur)
    x = seed
    out = []
    for i in range(n):
        x = (x * 1103515245 + 12345) % 2**31
        out.append(vol * (1.0 - i / n) * ((x / 2**30) - 1.0))
    return out


def mix(*parts: list[float]) -> list[float]:
    n = max((len(p) for p in parts), default=0)
    out = [0.0] * n
    for p in parts:
        for i, s in enumerate(p):
            out[i] += s
    return out


def _positive_duration(kind: str, dur) -> None:
    """Refuse a non-positive graph duration in plain words: it renders
    a 0-frame wav that --check then verifies as matching, so a sign
    typo in a cue would silently ship an empty placeholder."""
    if isinstance(dur, bool) or not isinstance(dur, (int, float)) or dur <= 0:
        raise ValueError(
            f"a {kind} node's duration is {dur!r}, not a positive number of seconds"
        )


def render(node: list) -> list[float]:
    """Render one cue graph: [sine f d v decay power] | [noise d v seed]
    | [mix node...] | [cat node...]."""
    kind = node[0]
    if kind == "sine":
        _positive_duration(kind, node[2])
        return sine(node[1], node[2], node[3], node[4], node[5])
    if kind == "noise":
        _positive_duration(kind, node[1])
        return noise(node[1], node[2], node[3])
    if kind == "mix":
        return mix(*[render(n) for n in node[1:]])
    if kind == "cat":
        out: list[float] = []
        for n in node[1:]:
            out += render(n)
        return out
    raise ValueError(f"unknown node {kind!r}")


def wav_bytes(samples: list[float], scale: int = 32000) -> bytes:
    """The demo's writer as bytes: clip to +-1.0, scale, mono 16-bit wav."""
    frames = b"".join(
        struct.pack("<h", int(max(-1.0, min(1.0, s)) * scale)) for s in samples
    )
    buf = io.BytesIO()
    with wave.open(buf, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(frames)
    return buf.getvalue()


def write_wav(path: Path, samples: list[float], scale: int = 32000) -> None:
    """Write one wav, creating parent folders.

    A destination whose parent cannot be created — the path runs
    through an existing file, or into a place the process may not
    write — raises ValueError in plain words naming the path and
    the OS reason, instead of escaping as a raw OSError traceback:
    the output folder is user-supplied, so its failures are user
    errors, not crashes."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(wav_bytes(samples, scale))
    except OSError as exc:
        raise ValueError(f"cannot write {path}: {exc.strerror or exc}") from exc
