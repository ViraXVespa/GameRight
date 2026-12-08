"""``gameright media sfx``: placeholder SFX wavs from a cue spec.

The audio half of the demo's media.py that stays in the tools repo
(audit decision 13): ``media.py sfx`` rendered placeholder sound
effects from ``tools/data/sfx-cues.json`` — one JSON entry per cue,
each a small synth graph (sine / noise / mix / cat). The generative
half of media.py is DepthDriver's now; this synth is a game-agnostic
utility with no model or image involvement, so it lives here.

The rendering is a faithful port of the demo's audio_lib + make_sfx
and MUST stay byte-identical to the wavs the demo produced: mono
22.05 kHz 16-bit, the same sine/noise formulas (including the float
seed arithmetic in the noise LCG), the same clip-and-scale writer.
The test suite pins two graphs to sha256 goldens rendered by the
demo's own code. Change a formula here only with a
regenerate-and-diff proof against the game repo's committed wavs
(``--check`` is that proof, run against the game tree).

Modes: write (default), ``--check`` (render to a temp dir and compare
with the written wavs; write nothing), ``--list`` (cue names only),
``--dry-run`` (report what would be written). ``--only`` and
``--prefix`` filter the cue set. A missing or malformed spec, and
unknown ``--only`` names, fail in plain words — nothing is written.
"""
from __future__ import annotations

import io
import json
import math
import struct
import wave
from pathlib import Path

from gameright.core.found import Found, _rel, _root

SR = 22050
DEFAULT_SPEC = "tools/data/sfx-cues.json"
DEFAULT_OUT_DIR = "assets/audio"
MAX_LISTED = 8


# ---------------------------------------------------------------------------
# synth — ported from the demo's tools/lib/media/audio_lib.py, byte-identical
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# cue spec
# ---------------------------------------------------------------------------


def _is_number(value) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float))


def _graph_error(node, prefix: str = "") -> str | None:
    """The first plain-words problem in one cue graph, or None.

    The loader validates what render() consumes bare — node kinds,
    arities, and the numeric fields inside the nodes — so a
    hand-authored typo refuses at load, in the same words the sibling
    scale check uses, instead of surfacing at render time as a raw
    Python error ("can't multiply sequence by non-int of type
    'float'", "list index out of range"). render() keeps its own
    guards for direct callers.
    """
    if not isinstance(node, list) or not node:
        return (
            f"{prefix}the node is {node!r}, not a node "
            "(a list starting with a node kind)"
        )
    kind = node[0]
    if kind in ("mix", "cat"):
        for child in node[1:]:
            err = _graph_error(child, f"{prefix}in a {kind} node, ")
            if err:
                return err
        return None
    if kind == "sine":
        if len(node) < 6:
            return (
                f"{prefix}a sine node has {len(node)} field(s), not the "
                "6 a sine node takes ([sine, freq, duration, volume, "
                "decay, power])"
            )
        for label, value in (
            ("freq", node[1]), ("duration", node[2]),
            ("volume", node[3]), ("power", node[5]),
        ):
            if not _is_number(value):
                return (
                    f"{prefix}a sine node's {label} is {value!r}, "
                    "which is not a number"
                )
        if node[2] <= 0:
            return (
                f"{prefix}a sine node's duration is {node[2]!r}, "
                "not a positive number of seconds"
            )
        if not 0 < node[1] <= SR / 2:
            return (
                f"{prefix}a sine node's freq is {node[1]!r}, not a "
                f"frequency in (0, {SR // 2}] Hz: the render rate is "
                f"{SR} Hz, so a tone above half of it (or at no "
                "frequency at all) cannot be in the wav"
            )
        if not isinstance(node[4], (bool, int, float)):
            return (
                f"{prefix}a sine node's decay is {node[4]!r}, "
                "which is not true or false"
            )
        return None
    if kind == "noise":
        if len(node) < 4:
            return (
                f"{prefix}a noise node has {len(node)} field(s), not "
                "the 4 a noise node takes ([noise, duration, volume, "
                "seed])"
            )
        for label, value in (
            ("duration", node[1]), ("volume", node[2]), ("seed", node[3]),
        ):
            if not _is_number(value):
                return (
                    f"{prefix}a noise node's {label} is {value!r}, "
                    "which is not a number"
                )
        if node[1] <= 0:
            return (
                f"{prefix}a noise node's duration is {node[1]!r}, "
                "not a positive number of seconds"
            )
        return None
    return f"{prefix}the node kind is {kind!r}, not one of sine, noise, mix, cat"


def load_cues(spec_path: Path) -> list[dict]:
    """The spec's cue list; raises ValueError in plain words when unusable."""
    try:
        text = spec_path.read_text(encoding="utf-8-sig")
    except OSError:
        raise ValueError(f"no cue spec at {spec_path}") from None
    try:
        spec = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"cue spec {spec_path} is not valid JSON: {exc}") from None
    cues = spec.get("cues") if isinstance(spec, dict) else None
    if not isinstance(cues, list):
        raise ValueError(f"cue spec {spec_path} has no \"cues\" list")
    seen_names: dict[str, int] = {}
    for i, cue in enumerate(cues):
        if not isinstance(cue, dict) or not all(k in cue for k in ("name", "graph", "scale")):
            raise ValueError(f"cue #{i + 1} in {spec_path} lacks a name, graph, or scale")
        name = cue["name"]
        if (
            not isinstance(name, str)
            or not name
            or name in (".", "..")
            or "/" in name
            or "\\" in name
        ):
            raise ValueError(
                f"cue #{i + 1} in {spec_path} has the name {name!r}, which is not "
                "a plain file name: a cue name becomes <name>.wav inside the "
                "output folder, so it cannot be empty or hold path separators"
            )
        if name in seen_names:
            raise ValueError(
                f"cue #{i + 1} in {spec_path} is also named {name!r} "
                f"(cue #{seen_names[name] + 1} uses it first): cue names "
                "become file names, so the later render would silently "
                "overwrite the earlier one"
            )
        seen_names[name] = i
        scale = cue["scale"]
        if isinstance(scale, bool) or not isinstance(scale, (int, float)):
            raise ValueError(
                f"cue #{i + 1} in {spec_path} has a scale of {scale!r}, "
                "which is not a number"
            )
        graph_err = _graph_error(cue["graph"])
        if graph_err:
            raise ValueError(
                f"cue #{i + 1} in {spec_path} has an unusable graph: "
                f"{graph_err}"
            )
    return cues


def split_names(text: str | None) -> list[str]:
    """Comma- or space-separated names, the house style for list options."""
    if not text:
        return []
    return [name for name in text.replace(",", " ").split() if name]


def select_cues(cues: list[dict], only: list[str], prefix: str) -> list[dict]:
    wanted = set(only)
    return [
        cue
        for cue in cues
        if (not wanted or cue["name"] in wanted) and cue["name"].startswith(prefix)
    ]


# ---------------------------------------------------------------------------
# the command
# ---------------------------------------------------------------------------


def build_sfx(
    root: Path,
    *,
    spec: str = DEFAULT_SPEC,
    only: str | None = None,
    prefix: str = "",
    out_dir: str = DEFAULT_OUT_DIR,
    list_only: bool = False,
    check: bool = False,
    dry_run: bool = False,
) -> Found:
    spec_path = Path(spec)
    if not spec_path.is_absolute():
        spec_path = root / spec_path
    try:
        all_cues = load_cues(spec_path)
    except ValueError as exc:
        return Found(
            lines=[
                f"{exc}.",
                "The spec is a JSON file with a \"cues\" list; each cue has a "
                "name, a synth graph, and a scale. In a game repo it lives at "
                f"{DEFAULT_SPEC} — pass --root with that tree, or --spec with "
                "another path.",
            ],
            status="FAIL",
            fields={"cues": 0, "found": 0},
        )
    only_names = split_names(only)
    missing = [n for n in only_names if n not in {c["name"] for c in all_cues}]
    if missing:
        return Found(
            lines=[
                f"Unknown cue(s): {', '.join(missing)}.",
                f"The spec at {_rel(root, spec_path)} defines "
                f"{len(all_cues)} cue(s); --list shows their names.",
            ],
            status="FAIL",
            fields={"cues": len(all_cues), "found": 0},
        )
    cues = select_cues(all_cues, only_names, prefix)
    out_path = Path(out_dir)
    if not out_path.is_absolute():
        out_path = root / out_path
    # --out-dir is documented as relative to --root, and cue names
    # already refuse to escape the tree; the directory itself did
    # not — "../../escaped" wrote its wavs outside the root and
    # reported PASS. Hold the resolved directory to the same
    # containment: inside the root (or the root itself) is fine,
    # anything else refuses before a byte is written or read.
    root_resolved = root.resolve()
    out_resolved = out_path.resolve()
    if out_resolved != root_resolved and root_resolved not in out_resolved.parents:
        return Found(
            lines=[
                f"--out-dir {out_dir} resolves to {out_resolved}, outside "
                f"the tree at {root_resolved}. The output folder stays "
                "inside --root; nothing was written.",
            ],
            status="FAIL",
            fields={"cues": len(all_cues), "found": 0},
        )
    out_path = out_resolved

    if list_only:
        lines = [cue["name"] for cue in cues]
        if not lines:
            lines = ["No cues match the filter."]
        return Found(lines=lines, status="INFO", fields={"cues": len(cues), "found": 1})

    if check:
        differ: list[str] = []
        for cue in cues:
            try:
                fresh = wav_bytes(render(cue["graph"]), cue["scale"])
            except (ValueError, IndexError, TypeError) as exc:
                differ.append(f"{cue['name']}.wav (cannot render: {exc})")
                continue
            real = out_path / f"{cue['name']}.wav"
            if not real.is_file() or real.read_bytes() != fresh:
                differ.append(f"{cue['name']}.wav")
        lines = [f"differs {name}" for name in differ[:MAX_LISTED]]
        if len(differ) > MAX_LISTED:
            lines.append(f"... and {len(differ) - MAX_LISTED} more")
        if differ:
            lines.append(
                f"next: {len(differ)} cue(s) differ from {_rel(root, out_path)}; "
                "if the spec change is intended, run `gameright media sfx` to rewrite, "
                "else revert the spec."
            )
        else:
            lines.append(f"all {len(cues)} cue(s) match {_rel(root, out_path)}")
        return Found(
            lines=lines,
            status="FAIL" if differ else "PASS",
            fields={"checked": len(cues), "differ": len(differ), "found": 1},
        )

    written = 0
    lines = []
    for i, cue in enumerate(cues):
        path = out_path / f"{cue['name']}.wav"
        try:
            samples = render(cue["graph"])
        except (ValueError, IndexError, TypeError) as exc:
            return Found(
                lines=[f"Cue {cue['name']!r} cannot be rendered: {exc}. Nothing further was written."],
                status="FAIL",
                fields={"cues": len(cues), "written": written, "found": 0},
            )
        if not dry_run:
            try:
                write_wav(path, samples, cue["scale"])
            except ValueError as exc:
                return Found(
                    lines=[f"Cue {cue['name']!r} cannot be written: {exc}. Nothing further was written."],
                    status="FAIL",
                    fields={"cues": len(cues), "written": written, "found": 0},
                )
            written += 1
        if i < MAX_LISTED:
            lines.append(f"sfx {_rel(root, path)}" + (" (dry-run)" if dry_run else ""))
    if len(cues) > MAX_LISTED:
        lines.append(f"... +{len(cues) - MAX_LISTED} more cues")
    if dry_run:
        lines.append("dry run: nothing was written")
    return Found(
        lines=lines,
        status="PASS",
        fields={"written": written, "cues": len(cues), "dir": _rel(root, out_path), "found": 1},
    )


# ---------------------------------------------------------------------------
# handler — thin registry adapter
# ---------------------------------------------------------------------------


def sfx(ctx) -> tuple[str, dict]:
    found = build_sfx(
        _root(ctx),
        spec=str(getattr(ctx.args, "spec", "") or DEFAULT_SPEC),
        only=getattr(ctx.args, "only", None),
        prefix=str(getattr(ctx.args, "prefix", "") or ""),
        out_dir=str(getattr(ctx.args, "out_dir", "") or DEFAULT_OUT_DIR),
        list_only=bool(getattr(ctx.args, "list", False)),
        check=bool(getattr(ctx.args, "check", False)),
        dry_run=bool(getattr(ctx.args, "dry_run", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
