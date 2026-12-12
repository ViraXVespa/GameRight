"""The campaign file and progress record: loading, validation,
checkpointing (``shot campaign``'s data layer; the driver is
``campaign``).

A campaign file (JSON) names the builds. Each build carries its
capture recipe in ``shot movie``'s own vocabulary (``movie``,
``root``, ``out``, optionally ``game``, ``godot``, ``show``,
``keep_raw``, ``lenient``, ``timeout``, ``log_dir``) and its verify
expectations (``verify``: ``min_sec``, ``max_sec``, ``width``,
``height``, and the freeze limits ``max_freeze_worst`` /
``max_freeze_total`` in seconds — all optional). Paths resolve
against the campaign file's folder, so a campaign folder is
relocatable. Validation is
total and happens before anything runs or is written: every refusal
below is a plain-words FAIL with nothing captured.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

_BUILD_KEYS = {"id", "root", "movie", "out", "game", "godot", "show",
               "keep_raw", "lenient", "timeout", "log_dir", "verify"}
_VERIFY_KEYS = {"min_sec", "max_sec", "width", "height",
                "max_freeze_worst", "max_freeze_total"}


def _unknown(data: dict, keys: set, what: str) -> str:
    extra = sorted(set(data) - keys)
    return f"Unknown {what} key(s): {', '.join(extra)}." if extra else ""


def load_campaign(path: Path) -> tuple[dict | None, str]:
    """(campaign, problem): the parsed file, or the refusal for it."""
    if not path.is_file():
        return None, f"No campaign file at {path}."
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, f"The campaign file at {path} does not read as JSON: {exc}."
    if not isinstance(data, dict):
        return None, "A campaign file is a JSON object: a name and a builds list."
    problem = _unknown(data, {"name", "builds"}, "campaign")
    builds = data.get("builds")
    if not problem and (not isinstance(builds, list) or not builds):
        problem = "The campaign names no builds: its builds list is missing or empty."
    seen: set[str] = set()
    for build in builds or []:
        if not problem:
            problem = _build_problem(build, seen)
    return (None, problem) if problem else (data, "")


def _build_problem(build: object, seen: set[str]) -> str:
    if not isinstance(build, dict):
        return "Every build is an object (id, root, movie, out, ...)."
    problem = _unknown(build, _BUILD_KEYS, "build")
    if problem:
        return problem
    for key in ("id", "root", "movie", "out"):
        if not isinstance(build.get(key), str) or not build[key]:
            return f"A build is missing its {key} (id, root, movie and out are required)."
    if build["id"] in seen:
        return f"Build id {build['id']!r} appears twice; ids are the record's keys."
    seen.add(build["id"])
    verify = build.get("verify") or {}
    if not isinstance(verify, dict):
        return f"Build {build['id']}: verify is an object of expectations."
    problem = _unknown(verify, _VERIFY_KEYS, "verify")
    if problem:
        return f"Build {build['id']}: {problem[0].lower()}{problem[1:]}"
    for key, value in verify.items():
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return f"Build {build['id']}: verify {key} is a number, not {value!r}."
    return ""


def load_state(path: Path) -> tuple[dict | None, str]:
    """(state, problem): a missing record is a fresh campaign; a
    corrupt one refuses — the record is the resume truth, and
    discarding it silently would re-capture on a guess."""
    if not path.exists():
        return {"builds": {}}, ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, f"The progress record at {path} does not read as JSON: {exc}. Fix or remove it; nothing was run."
    if not isinstance(data, dict) or not isinstance(data.get("builds"), dict):
        return None, f"The progress record at {path} is not a campaign record (an object with a builds object). Nothing was run."
    return data, ""


def save_state(path: Path, state: dict) -> None:
    """Checkpoint atomically: a kill mid-write never halves it."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def movie_argv(build: dict, base: Path, godot_override: str) -> list[str]:
    """The build's recipe as a ``shot movie`` argv."""
    argv = ["shot", "movie", "--name", build["movie"],
            "--root", str(base / build["root"]),
            "--out", str(base / build["out"])]
    for key, flag in (("game", "--game"), ("log_dir", "--log-dir")):
        if build.get(key):
            argv += [flag, str(base / str(build[key]))]
    godot = godot_override or str(build.get("godot") or "")
    if godot:
        argv += ["--godot", godot]
    for key in ("show", "timeout"):
        if build.get(key) is not None:
            argv += [f"--{key}", str(int(build[key]))]
    for key in ("keep_raw", "lenient"):
        if build.get(key):
            argv.append(f"--{key.replace('_', '-')}")
    return argv
