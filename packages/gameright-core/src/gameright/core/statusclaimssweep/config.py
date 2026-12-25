from __future__ import annotations
from pathlib import Path
from .. import statusactive, statusclaimboard, statusclaimjournal


CONFIG_REL = ".github/claims-sweep.yml"


TIME_FMT = "%Y-%m-%dT%H:%M:%SZ"


MARK = statusactive.SWEEP_MARK


DEFAULTS = {
    "label": statusclaimboard.CLAIM_LABEL,
    "active_label": statusclaimboard.ACTIVE_LABEL,
}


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
        cfg[key] = val.strip("'\"")
    if not cfg["label"]:
        raise ValueError("claims-sweep.yml: label must not be empty")
    if not cfg["active_label"]:
        raise ValueError(
            "claims-sweep.yml: active_label must not be empty"
        )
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


def is_bot(user: dict | None) -> bool:
    user = user or {}
    return user.get("type") == "Bot" or str(user.get("login", "")).endswith("[bot]")


def _sweep_comments(comments: list[dict]) -> list[tuple[str, dict]]:
    """The sweep's own act records on one issue, in
    order: (kind, fields) per marked comment. Only
    the sweep's own (bot) comments count — a quoted
    marker in a person's comment is prose, not state."""
    out: list[tuple[str, dict]] = []
    for c in comments:
        if not is_bot(c.get("user")):
            continue
        found = statusactive.sweep_marker(c.get("body"))
        if found is not None:
            out.append(found)
    return out


def _named_lapses(comments: list[dict]) -> set[str]:
    """The holds (by their `since`) whose lapse this
    sweep has already named on the issue."""
    return {
        fields["since"]
        for kind, fields in _sweep_comments(comments)
        if kind == "lapsed" and fields.get("since")
    }


def _formations(comments: list[dict]) -> set[tuple[str, str]]:
    """The collision formations named on the issue:
    (standing hold's since, colliding hold's since)
    per naming. The lift is silent (issue #1369), so
    no lift state stands to read; `collisionlift`
    markers from before the cut still read as a
    naming of their pair — the pair was named, and
    nothing acts on it either way once it stops
    standing."""
    out: set[tuple[str, str]] = set()
    for kind, fields in _sweep_comments(comments):
        pair = (fields.get("first", ""), fields.get("second", ""))
        if kind in ("collision", "collisionlift") and all(pair):
            out.add(pair)
    return out
