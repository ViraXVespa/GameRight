from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _clip, _missing_root, _rel, _root
from ..parse import _float, _int
from ..protocol import FLOW_DIR, SHOT_MARK_RE, scan_output


def movie_catalog_error(data: dict) -> str:
    """'' when every catalog section present carries the shape its
    readers walk — "movies"/"scenarios"/"views" are objects whose
    entries are objects, "sets" is an object whose entries are lists
    of names, and the fields the compose path consumes carry their
    types (a movie's fps/width/height and the header numbers a
    movie or scenario may set are whole numbers; a movie's
    "timeline" and a scenario's "steps" are lists) — else the
    plain-words problem with the first gap. Checked at the load so
    a wrong-typed section or field refuses instead of crashing the
    list or the compose further down. The whole-number check is
    int()'s own acceptance (see parse._int): numeric strings
    parse, as they always have through the compose."""
    for section in ("movies", "scenarios", "views"):
        if section not in data:
            continue
        entries = data[section]
        if not isinstance(entries, dict):
            return (f'"{section}" is not an object: it maps each '
                    "name to its entry object")
        for name, entry in entries.items():
            if not isinstance(entry, dict):
                return f'"{section}" entry {name!r} is not an object'
    if "sets" in data:
        sets = data["sets"]
        if not isinstance(sets, dict):
            return ('"sets" is not an object: it maps each set name '
                    "to its list of view names")
        for name, entry in sets.items():
            if (not isinstance(entry, list)
                    or any(not isinstance(v, str) for v in entry)):
                return f'"sets" entry {name!r} is not a list of view names'
    for name, entry in data.get("movies", {}).items():
        for key in ("fps", "width", "height", "settle_ms", "seed", "floor"):
            if key not in entry:
                continue
            _num, err = _int(entry[key], 0)
            if entry[key] is None or err:
                return (f'"movies" entry {name!r}: "{key}" is '
                        f'{entry[key]!r}, not a whole number')
        if "timeline" in entry and not isinstance(entry["timeline"], list):
            return (f'"movies" entry {name!r}: "timeline" is not a list: '
                    "it is the movie's steps, in order")
    for name, entry in data.get("scenarios", {}).items():
        for key in ("settle_ms", "seed", "floor"):
            if key not in entry:
                continue
            _num, err = _int(entry[key], 0)
            if entry[key] is None or err:
                return (f'"scenarios" entry {name!r}: "{key}" is '
                        f'{entry[key]!r}, not a whole number')
        if "steps" in entry and not isinstance(entry["steps"], list):
            return (f'"scenarios" entry {name!r}: "steps" is not a list: '
                    "it is the scenario's setup steps, in order")
    return ""


def build_movie_list(data: dict) -> list[str]:
    lines = []
    for n, m in data.get("movies", {}).items():
        lines.append(f"movie {n} | {m.get('scenario')} | {m.get('about', '')}")
    for n, s in data.get("scenarios", {}).items():
        lines.append(f"scenario {n} | {s.get('about', '') or '%s@%s' % (s.get('flow'), s.get('state'))}")
    for n, v in data.get("views", {}).items():
        lines.append(f"view {n} | {v.get('about', '')}")
    for n, v in data.get("sets", {}).items():
        lines.append(f"set {n} | {', '.join(v)}")
    return lines


def _movie_verdict_reasons(outcome) -> list[str]:
    """Why a movie run's verdict is not a clean PASS, in plain words
    (pure). The cut gate reports these rather than blaming the
    marks: the error lines the verdict counted (the first quoted),
    a closing still that never landed, a non-zero exit, a timeout.
    Empty when the verdict passed — then only the marks can have
    stopped the cut."""
    fields = outcome.fields
    reasons: list[str] = []
    errors = int(fields.get("errors", 0) or 0)
    if errors:
        _shots, err_lines = scan_output(outcome.output)
        first = _clip(err_lines[0]) if err_lines else ""
        reasons.append(
            f"{errors} error line(s) in the run output"
            + (f"; first: {first}" if first else ""))
    if fields.get("band") == "fail":
        reasons.append("the closing still (end.png) is missing or not a readable PNG")
    rc = fields.get("rc")
    if rc not in (0, None):
        if rc == -1:
            reasons.append("godot did not finish inside the timeout; the run was stopped")
        else:
            reasons.append(f"godot exited with code {rc}")
    if not reasons and outcome.status != "PASS":
        reasons.append(f"the run's verdict is {outcome.status}")
    return reasons


def _movie_marks_line(at: dict[str, int]) -> str:
    """The marks' true state, in plain words: which of the composed
    flow's start/end marks the run printed, and at which frames. A
    recording that reached its end mark is never reported as
    missing it (#230)."""
    seen = [f"{name} mark at frame {at[name]}"
            for name in ("start", "end") if name in at]
    if len(seen) == 2:
        return ("marks: " + " and ".join(seen)
                + " — the recording ran to its end mark.")
    if seen:
        missing = "end" if "end" not in at else "start"
        return (f"marks: {seen[0]}; the {missing} mark was never printed"
                " — the recording is incomplete.")
    return ("marks: neither the start nor the end mark was printed"
            " — the recording is incomplete.")


def _raw_frame_numbers(raw: Path) -> list[int]:
    """The frame numbers movie maker wrote into the raw folder."""
    return sorted(int(p.stem[1:]) for p in raw.glob("f[0-9]*.png")
                  if p.stem[1:].isdigit())
