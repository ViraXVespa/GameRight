from __future__ import annotations
import json
import os
from pathlib import Path
from .. import watchverdict


STATE_ENV = "GAMERIGHT_WATCH_STATE"


def default_state_path() -> Path:
    named = os.environ.get(STATE_ENV)
    if named:
        return Path(named).expanduser()
    return Path.home() / ".local" / "state" / "gameright" / "watch.json"


def state_path(ctx) -> Path:
    named = str(getattr(ctx.args, "state", "") or "")
    return Path(named).expanduser() if named else default_state_path()


def load_state(path: Path) -> tuple[dict, str]:
    """(state, problem): a missing file is a fresh state,
    never an error. An unreadable or misshapen file is a
    problem in plain words, and the caller refuses rather
    than starting over it: a silent reset would drop
    registrations and fired records, and dropped fired
    records refire."""
    if not path.is_file():
        return watchverdict.new_state(), ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return watchverdict.new_state(), f"the watch state at {path} cannot be read ({exc})"
    if not isinstance(data, dict) or not isinstance(data.get("registrations"), list):
        return watchverdict.new_state(), f"the watch state at {path} is not a watch state (no registrations list)"
    for key, kind in (
        ("runs", dict), ("suites", dict), ("fired", list), ("mergeable", dict),
        ("label_stale", dict), ("base_fact", dict), ("stale_course", dict),
        ("reconciled", list), ("reconcile_failures", dict),
        ("main", dict), ("residuals", dict),
    ):
        if not isinstance(data.get(key), kind):
            data[key] = kind()
    return data, ""


def save_state(path: Path, state: dict) -> None:
    """Write the state whole, via a sibling temp file, so
    a crash mid-write never leaves half a state behind."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def append_events(sink: Path, events: list[dict]) -> None:
    """Append event records to the sink, one JSON object
    per line: the sink is the destination's inbox, and a
    line is the unit the desk consumes."""
    sink.parent.mkdir(parents=True, exist_ok=True)
    with sink.open("a", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event, sort_keys=True) + "\n")
