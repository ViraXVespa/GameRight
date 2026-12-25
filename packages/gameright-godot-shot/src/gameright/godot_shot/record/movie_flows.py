from __future__ import annotations
from pathlib import Path
from ..protocol import FLOW_DIR, SHOT_MARK_RE, scan_output
from .movie_catalog import _raw_frame_numbers


MOVIE_DATA = "tools/data/movies.json"


MOVIE_HEADER = ("scene", "hud", "show", "zoom", "settle_ms", "seed", "floor", "px", "pz")


def movie_state_flow(flow: dict, state: str) -> dict | None:
    """The flow cut after its top-level shot named `state`: earlier
    shots and their text asserts are dropped, setup steps stay."""
    steps = flow.get("steps", [])
    idx = next((i for i, s in enumerate(steps)
                if isinstance(s, dict) and s.get("op") == "shot" and s.get("name") == state), -1)
    if idx < 0:
        return None
    keep = [s for s in steps[:idx]
            if not (isinstance(s, dict) and s.get("op") in ("shot", "assert_texts"))]
    keep.append(steps[idx])
    return {**{k: v for k, v in flow.items() if k != "steps"}, "steps": keep}


def movie_scenario_flow(root: Path, sc: dict, flows: dict[str, dict]) -> tuple[dict, str]:
    """Header keys + setup steps of a scenario; ({}, error) on trouble."""
    if sc.get("flow"):
        base = flows.get(str(sc["flow"]))
        if base is None:
            return {}, f"scenario flow {sc['flow']!r} is not in {FLOW_DIR}"
        cut = movie_state_flow(base, str(sc.get("state", "")))
        if cut is None:
            return {}, f"flow {sc['flow']} has no state {sc.get('state')!r}"
        return ({**{k: cut[k] for k in MOVIE_HEADER if k in cut},
                 "steps": cut["steps"][:-1] + list(sc.get("steps", []))}, "")
    return ({**{k: sc[k] for k in MOVIE_HEADER if k in sc},
             "steps": list(sc.get("steps", []))}, "")


def movie_compose(data: dict, name: str, root: Path, flows: dict[str, dict]) -> tuple[dict, str]:
    """One shot flow for a movie: scenario setup, mark start, timeline,
    mark end, a closing still. ({}, error) on trouble."""
    mv = data.get("movies", {}).get(name)
    if mv is None:
        have = ", ".join(sorted(data.get("movies", {})))
        return {}, f"no movie {name!r} (have: {have})"
    sc = data.get("scenarios", {}).get(mv.get("scenario", ""))
    if sc is None:
        return {}, f"movie {name}: no scenario {mv.get('scenario')!r}"
    base, err = movie_scenario_flow(root, sc, flows)
    if err:
        return {}, f"movie {name}: {err}"
    head = {**{k: v for k, v in base.items() if k != "steps"},
            **{k: mv[k] for k in MOVIE_HEADER if k in mv}}
    fps = int(mv.get("fps", 30))
    return ({
        "about": f"movie {name}: {mv.get('about', '')}",
        **head,
        "width": int(mv.get("width", 1280)),
        "height": int(mv.get("height", 720)),
        "fixed_fps": fps,
        "steps": base["steps"] + [{"op": "mark", "name": "start"}]
        + list(mv.get("timeline", []))
        + [{"op": "mark", "name": "end"}, {"op": "shot", "name": "end"}],
    }, "")


def movie_marks(lines: list[str]) -> dict[str, int]:
    """{mark name: frame} from a shot run's SHOT: mark lines."""
    out: dict[str, int] = {}
    for ln in lines:
        m = SHOT_MARK_RE.search(ln)
        if m:
            out[m.group(1)] = int(m.group(2))
    return out


MEDIA_MISSING = (
    "shot movie encoding needs gameright-media: "
    'pip install "gameright-godot-shot[movie]" (or pip install gameright-media)'
)


def _media_clip():
    """gameright-media's clip module, or None when that toolset is not
    installed. The movie encode reaches it lazily — godot-shot
    declares gameright-media only as its optional `movie` extra (see
    its pyproject), never a hard dependency: without it the group
    works and only a movie encode cannot run, so the encode door
    refuses plainly instead of dying on the import."""
    try:
        from gameright.media import clip
    except ImportError:
        return None
    return clip


def movie_cut(raw: Path, at: dict[str, int], fps: int, out: Path,
              size: tuple[int, int] = (0, 0)) -> tuple[int, int, str]:
    """Encode raw/f%08d.png from the start mark to the end mark;
    (first frame, count, error)."""
    media_clip = _media_clip()
    if media_clip is None:
        return 0, 0, MEDIA_MISSING

    have = _raw_frame_numbers(raw)
    if not have:
        return 0, 0, f"movie maker wrote no frames in {raw}"
    first = max(have[0], min(at.get("start", have[0]), have[-1]))
    last = max(first, min(at.get("end", have[-1]), have[-1]))
    try:
        media_clip.encode_seq(raw / "f%08d.png", fps, first, last - first + 1, out, size)
    except media_clip.ClipError as exc:
        return 0, 0, str(exc)
    return first, last - first + 1, ""
