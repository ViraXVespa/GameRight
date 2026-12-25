from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _clip, _missing_root, _rel, _root
from ..parse import _float, _int
from ..protocol import FLOW_DIR, FLOW_KEYS, ShotConfig
from .listing import _load_declared_json, flow_files, load_flow


SCENE_DATA = "tools/data/scenes.json"


def scene_declaration_error(data: dict) -> str:
    """'' when the scenes declaration carries the shape load_scenes
    reads — a "scenes" list of objects, each with a non-empty
    string "name" and an optional string "flag" (the protocol flag
    the scene is shot under, for a tree whose driver knows a scene
    by another name), no name twice — else the plain-words problem
    with the first gap. Checked at the load so a misshapen
    declaration refuses instead of silently reading as no
    declaration at all (the movie catalog discipline)."""
    if "scenes" not in data:
        return ("no \"scenes\": the file declares its scenes under "
                "that key (an empty list declares none)")
    scenes = data["scenes"]
    if not isinstance(scenes, list):
        return "\"scenes\" is not a list of scene objects"
    seen: set[str] = set()
    for i, entry in enumerate(scenes):
        where = f"scene {i + 1}"
        if not isinstance(entry, dict):
            return f'{where} is not an object with a "name" (and an optional "flag")'
        name = entry.get("name")
        if not isinstance(name, str) or not name:
            return f'{where}: "name" is {name!r}, not a scene name'
        if name in seen:
            return f"scene {name!r} is declared twice"
        seen.add(name)
        flag = entry.get("flag", "")
        if not isinstance(flag, str):
            return f"scene {name!r}: \"flag\" is {flag!r}, not text"
    return ""


def load_scenes(root: Path) -> tuple[list[tuple[str, str]] | None, str]:
    """(declared scenes, error) from the tree's tools/data/scenes.json.

    The scenes are (name, flag) pairs in declaration order; flag is
    "" when the entry names none, meaning the scene's own name is
    the protocol flag it is shot under. (None, "") when the tree
    declares no scenes file: capture then accepts any scene name
    and passes it to the driver verbatim. A present
    but unreadable or misshapen file comes back as an error, never
    as a silent fall back to no declaration."""
    path = root / SCENE_DATA
    data, problem, _found = _load_declared_json(root, SCENE_DATA)
    if data is None:
        return None, problem
    err = scene_declaration_error(data)
    if err:
        return None, f"Bad scenes declaration in {_rel(root, path)}: {err}."
    return [(str(e["name"]), str(e.get("flag", ""))) for e in data["scenes"]], ""


def _flows_by_name(root: Path) -> dict[str, dict]:
    """Flow name -> flow data, for every flow file in the tree."""
    out: dict[str, dict] = {}
    for path in flow_files(root):
        data = load_flow(path)
        if data is not None:
            out[str(data.get("name") or path.stem)] = data
    return out


#: The flow-header keys the header coercion feeds to int().
INT_FLOW_KEYS = ("settle_ms", "seed", "floor", "width", "height", "fixed_fps")


def flow_header_error(data: dict) -> str:
    """'' when every numeric header key present carries a whole
    number, else the plain-words problem with the first gap.

    The header coercion (_cfg_from_flow, and with it every run a
    flow header feeds) does bare int() on these keys, so a
    wrong-typed value — "720p", "first", a list — would die as a
    traceback mid-run. Checked where a flow is loaded, so the
    owning command refuses in plain words instead. The accepted
    set is int()'s own (see parse._int): numeric strings parse,
    as they always have; a bool, a list, None, or a non-numeric
    string does not."""
    for key in INT_FLOW_KEYS:
        if key not in data:
            continue
        value = data[key]
        _num, err = _int(value, 0)
        if value is None or err:
            return f'"{key}" is {value!r}, not a whole number'
    return ""


def _steps_shape_error(steps: object) -> str:
    """'' when every entry of a steps list is a step object (a dict,
    whose own nested "steps", when present, is likewise a list of
    step objects — the shape _count_ops walks), else the problem."""
    for i, step in enumerate(steps):  # type: ignore[arg-type]
        if not isinstance(step, dict):
            return f"step {i} is {step!r}, not a step object"
        nested = step.get("steps")
        if nested is not None:
            if not isinstance(nested, list):
                return f"step {i}'s \"steps\" is {nested!r}, not a list of steps"
            err = _steps_shape_error(nested)
            if err:
                return err
    return ""


def flow_steps_error(data: dict) -> str:
    """'' when the flow's steps can run, else the plain-words problem.

    The flow runner hands the flow file to the game and waits: a flow
    whose "steps" is missing, not a list, empty, or holds entries
    that are not step objects has nothing to run — yet the run still
    launched Godot and burned the whole per-flow timeout before
    failing. The surveys already know better (shot flows counts such
    a flow shots=0; shot gaps calls "no shot step" a problem), so the
    runner refuses the same shapes at load, before any launch.
    """
    if "steps" not in data:
        return '"steps" is missing: a flow is a list of steps'
    steps = data["steps"]
    if not isinstance(steps, list):
        return f'"steps" is {steps!r}, not a list of steps'
    if not steps:
        return '"steps" is an empty list: the flow has no steps to run'
    return _steps_shape_error(steps)


def _cfg_from_flow(data: dict) -> ShotConfig:
    """A ShotConfig from a flow's header keys (the flow() subset).

    Callers validate user-authored flows with flow_header_error
    first; this coercion assumes the numeric keys pass it."""
    cfg = ShotConfig()
    for key in FLOW_KEYS:
        if key not in data:
            continue
        value = data[key]
        if key == "scene":
            cfg.scene = str(value)
        elif key == "hud":
            cfg.hud = 1 if value else 0
        elif key == "show":
            cfg.show = 1 if value else 0
        elif key == "zoom":
            cfg.zoom, _ = _float(value, cfg.zoom)
        elif key == "settle_ms":
            cfg.settle_ms = int(value)
        elif key == "seed":
            cfg.seed = int(value)
        elif key == "floor":
            cfg.floor = int(value)
        elif key == "px":
            cfg.px = str(value)
        elif key == "pz":
            cfg.pz = str(value)
        elif key == "width":
            cfg.width = int(value)
        elif key == "height":
            cfg.height = int(value)
        elif key == "fixed_fps":
            cfg.fixed_fps = int(value)
    return cfg
