import json
import os
from . import home
from .home import DEFAULT_SETTINGS, die


def read_settings():
    """(settings, source): source names where the stated form
    stands. (None, error) when a settings file exists but cannot be
    read or carries insane values — UNKNOWN, never the defaults."""
    if not home.SETTINGS_FILE.exists():
        return dict(DEFAULT_SETTINGS), "commissioned defaults (no settings file)"
    try:
        data = json.loads(home.SETTINGS_FILE.read_text())
    except (OSError, json.JSONDecodeError) as e:
        return None, f"settings file unreadable: {e}"
    if not isinstance(data, dict):
        return None, "settings file is not a JSON object"
    enf = data.get("enforcement")
    if enf not in ("on", "off"):
        return None, f"settings enforcement is {enf!r} (accepted: on, off)"
    cap = data.get("cap")
    if not isinstance(cap, int) or isinstance(cap, bool) or cap < 1:
        return None, f"settings cap is {cap!r} (accepted: a positive integer)"
    if "wait_bound_seconds" not in data:
        bound = DEFAULT_SETTINGS["wait_bound_seconds"]
    else:
        bound = data.get("wait_bound_seconds")
        if (not isinstance(bound, int) or isinstance(bound, bool)
                or bound < 1):
            return None, (
                f"settings wait_bound_seconds is {bound!r} "
                "(accepted: a positive integer)")
    return {
        "enforcement": enf,
        "cap": cap,
        "wait_bound_seconds": bound,
    }, str(home.SETTINGS_FILE)


def write_settings(settings):
    home.SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = home.SETTINGS_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(settings, indent=2) + "\n", newline="\n")
    os.replace(tmp, home.SETTINGS_FILE)


def settings_cmd(args):
    settings, source = read_settings()
    if settings is None:
        die(f"settings UNKNOWN ({source}); refusing to write over a "
            "stated form that cannot be read")
    changed = False
    if args.enforcement is not None:
        settings["enforcement"] = args.enforcement
        changed = True
    if args.cap is not None:
        if args.cap < 1:
            die(f"cap must be a positive integer, got {args.cap}")
        settings["cap"] = args.cap
        changed = True
    if args.wait_bound is not None:
        if args.wait_bound < 1:
            die(f"wait bound must be a positive integer, "
                f"got {args.wait_bound}")
        settings["wait_bound_seconds"] = args.wait_bound
        changed = True
    if changed:
        write_settings(settings)
        source = str(home.SETTINGS_FILE)
    print(f"enforcement: {settings['enforcement']}")
    print(f"cap: {settings['cap']}")
    print(f"wait bound: {settings['wait_bound_seconds']}s")
    print(f"settings: {source}")
    return 0
