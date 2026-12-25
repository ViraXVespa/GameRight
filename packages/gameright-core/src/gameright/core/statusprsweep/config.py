from __future__ import annotations
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path


CONFIG_REL = ".github/pr-sweep.yml"


TIME_FMT = "%Y-%m-%dT%H:%M:%SZ"


MARK = "gr-pr-sweep"


DEFAULTS = {
    "label": "ci-suppressed",
    "grace_minutes": 10,
    "cure_label": "cure-ready",
    "stale_minutes": 30,
}


MARKER = re.compile(r"<!--\s*" + MARK + r":(\w+)((?:\s+\w+=\S+)*)\s*-->")


def parse_time(text: str) -> datetime:
    return datetime.strptime(text.replace("+00:00", "Z"), TIME_FMT).replace(
        tzinfo=timezone.utc
    )


def fmt_time(when: datetime) -> str:
    return when.astimezone(timezone.utc).strftime(TIME_FMT)


def age_words(age: timedelta) -> str:
    minutes = int(age.total_seconds() // 60)
    if minutes >= 120:
        return f"about {minutes // 60} hours"
    if minutes >= 60:
        return "about an hour"
    return f"{minutes} minutes"


def parse_config(text: str) -> dict:
    """The config is flat: `key: value`. Comments start with #."""
    cfg = dict(DEFAULTS)
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, _, val = line.partition(":")
        key, val = key.strip(), val.strip()
        if key not in DEFAULTS:
            continue
        if isinstance(DEFAULTS[key], int):
            cfg[key] = int(val)
        else:
            cfg[key] = val.strip("'\"")
    if not cfg["label"]:
        raise ValueError("pr-sweep.yml: label must not be empty")
    if not cfg["cure_label"]:
        raise ValueError("pr-sweep.yml: cure_label must not be empty")
    if cfg["grace_minutes"] < 0:
        raise ValueError("pr-sweep.yml: grace_minutes must be 0 or more")
    if cfg["stale_minutes"] < 0:
        raise ValueError("pr-sweep.yml: stale_minutes must be 0 or more")
    return cfg


def load_config(root: Path) -> dict:
    path = root / CONFIG_REL
    return (
        parse_config(path.read_text(encoding="utf-8"))
        if path.is_file()
        else dict(DEFAULTS)
    )


def marker(kind: str, **fields: str) -> str:
    body = "".join(f" {k}={v}" for k, v in fields.items())
    return f"<!-- {MARK}:{kind}{body} -->"


def read_marker(body: str) -> tuple[str, dict] | None:
    m = MARKER.search(body or "")
    if not m:
        return None
    return m.group(1), dict(pair.split("=", 1) for pair in m.group(2).split())


def is_bot(user: dict | None) -> bool:
    user = user or {}
    return user.get("type") == "Bot" or str(user.get("login", "")).endswith("[bot]")


def _join(*parts: str) -> str:
    return "".join(parts)


def directive_forms() -> tuple[list[str], str]:
    """The suppression directives GitHub honours in a commit message,
    assembled from fragments so the literal strings appear nowhere in
    this tree. Returns the bracketed forms and the trailer prefix;
    matching is case-insensitive."""
    verb = _join("sk", "ip")
    acts = _join("act", "ions")
    ci = _join("c", "i")
    neg = _join("n", "o")
    bracketed = [f"[{a} {b}]" for a, b in
                 ((verb, ci), (ci, verb), (neg, ci), (verb, acts), (acts, verb))]
    trailer = verb + _join("-", "checks", ":")
    return bracketed, trailer


def carries_directive(message: str) -> bool:
    """True when the message carries a suppression directive, in any of
    its bracketed forms or as a checks trailer set to true."""
    text = (message or "").lower()
    bracketed, trailer = directive_forms()
    if any(form in text for form in bracketed):
        return True
    return re.search(re.escape(trailer) + r"\s*true\b", text) is not None
