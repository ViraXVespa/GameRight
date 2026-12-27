from __future__ import annotations
import re
from pathlib import Path


CONFIG_REL = ".github/issue-sort.yml"


CODEMAP_SOURCE_REL = "design/code-map-rows.md"


CODEMAP_REL = "design/code-map.md"


ROUTES_REL = "design/routes.yaml"


SORT_MARK = "gr-issue-sort"


ROUTE_MARK = "gr-issue-route"


_SORT_MARKER = re.compile(
    r"<!--\s*" + SORT_MARK + r":(\w+)((?:\s+\w+=\S+)*)\s*-->"
)


_ROUTE_MARKER = re.compile(
    r"<!--\s*" + ROUTE_MARK + r":(\w+)((?:\s+\w+=\S+)*)\s*-->"
)


STATES = (
    "blocked",
    "needs-design-decision",
    "awaiting-verdict",
    "waiting-external",
    "claimed",
    "audit",
    "blind",
    "buildable",
)


_PATH_TOKEN = re.compile(r"[A-Za-z0-9_.~-]+(?:/[A-Za-z0-9_.~-]+)+")


def parse_config(text: str) -> dict:
    """Flat keys plus the one nested block,
    `template_rows:`. Comments start with #.

    Honoured flat keys are `default_desk` and
    `desks` (a comma-separated vocabulary); a
    template row's value is a row slug (spaces are
    not slugs — the coupled form states rows
    by the slugs the board's code-map declares).
    A declared default outside the declared desk
    vocabulary, or a template value that is not a
    slug, is a malformed file and raises.
    """
    cfg: dict = {"default_desk": "", "desks": [], "template_rows": {}}
    section = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if line[0] not in " \t":
            key, _, val = line.partition(":")
            key, val = key.strip(), val.strip().strip("'\"")
            section = key if key == "template_rows" else None
            if key == "default_desk":
                cfg["default_desk"] = val
            elif key == "desks":
                cfg["desks"] = [
                    d.strip() for d in val.split(",") if d.strip()
                ]
        elif section == "template_rows":
            key, _, val = line.strip().partition(":")
            if key.strip() and val.strip():
                cfg["template_rows"][key.strip()] = val.strip().strip("'\"")
    if (
        cfg["default_desk"]
        and cfg["desks"]
        and cfg["default_desk"] not in cfg["desks"]
    ):
        raise ValueError(
            "issue-sort.yml: default_desk "
            f"{cfg['default_desk']!r} is not one of the declared "
            f"desks ({', '.join(cfg['desks'])})"
        )
    for label, slug in cfg["template_rows"].items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
            raise ValueError(
                f"issue-sort.yml: template_rows {label!r} names "
                f"{slug!r}, which is not a row slug"
            )
    return cfg


def load_config(root: Path) -> dict:
    path = root / CONFIG_REL
    return (
        parse_config(path.read_text(encoding="utf-8"))
        if path.is_file()
        else {"default_desk": "", "desks": [], "template_rows": {}}
    )


def marker(kind: str, **fields: str) -> str:
    body = "".join(f" {k}={v}" for k, v in fields.items())
    return f"<!-- {SORT_MARK}:{kind}{body} -->"


def read_marker(body: str) -> tuple[str, dict] | None:
    m = _SORT_MARKER.search(body or "")
    if not m:
        return None
    return m.group(1), dict(
        pair.split("=", 1) for pair in m.group(2).split()
    )


def is_bot(user: dict | None) -> bool:
    user = user or {}
    return user.get("type") == "Bot" or str(
        user.get("login", "")
    ).endswith("[bot]")


def _prior_sort(comments: list) -> dict | None:
    """The fields of the sorter's latest standing
    sort comment on an issue, or None. Only the
    sorter's own (bot) comments count — a quoted
    marker in a person's comment is prose."""
    prior = None
    for c in comments:
        if not isinstance(c, dict) or not is_bot(c.get("user")):
            continue
        found = read_marker(c.get("body") or "")
        if found and found[0] == "sorted":
            prior = found[1]
    return prior
