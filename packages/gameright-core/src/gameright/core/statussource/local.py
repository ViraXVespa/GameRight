from __future__ import annotations
import fnmatch
import re
from pathlib import Path
from .claims import _outcome


def _count_under_method(fields: dict, base: Path) -> dict:
    raw_value = fields.get("value", "")
    roots = fields.get("roots", "").split()
    if not raw_value or not roots:
        return _outcome(
            "unverifiable",
            "no method stated: the claim names no value, "
            "or no roots to re-run the count over",
        )
    try:
        claimed = int(raw_value.replace(",", ""))
    except ValueError:
        return _outcome(
            "unverifiable",
            f"no method stated: the claimed value {raw_value} is not a count",
        )
    kind = fields.get("kind", "files")
    if kind not in ("files", "lines", "matches"):
        return _outcome(
            "unverifiable",
            f"no method stated: the kind {kind} is not one of "
            "files / lines / matches",
        )
    needle = fields.get("match", "")
    if kind == "matches" and not needle:
        return _outcome(
            "unverifiable",
            "no method stated: a matches count names no literal to count",
        )
    includes = fields.get("include", "").split()
    excludes = fields.get("exclude", "").split()

    def wanted(relative: str, name: str) -> bool:
        if includes and not any(
            fnmatch.fnmatch(relative, glob) or fnmatch.fnmatch(name, glob)
            for glob in includes
        ):
            return False
        parts = relative.split("/")
        return not any(
            fnmatch.fnmatch(relative, glob)
            or fnmatch.fnmatch(name, glob)
            or any(fnmatch.fnmatch(part, glob) for part in parts)
            for glob in excludes
        )

    total = 0
    for root_text in roots:
        root = Path(root_text).expanduser()
        if not root.is_absolute():
            root = base / root
        if not root.exists():
            return _outcome(
                "unverifiable",
                f"the method's root {root_text} cannot be read: "
                "it does not stand",
            )
        files = [root] if root.is_file() else sorted(
            path for path in root.rglob("*") if path.is_file()
        )
        for path in files:
            relative = (
                path.name if root.is_file()
                else path.relative_to(root).as_posix()
            )
            if not wanted(relative, path.name):
                continue
            if kind == "files":
                total += 1
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="strict")
            except (OSError, UnicodeDecodeError):
                return _outcome(
                    "unverifiable",
                    f"the method's file {relative} cannot be "
                    "read as UTF-8 text",
                )
            total += (
                len(text.splitlines()) if kind == "lines"
                else text.count(needle)
            )
    method = f"roots {' '.join(roots)}, kind {kind}"
    if claimed != total:
        return _outcome(
            "refuted",
            f"the count re-run under its stated method "
            f"({method}) reads {total}, not {claimed}",
        )
    return _outcome(
        "verified", f"the count re-run under its stated method ({method}) reads {total}"
    )


def _check_quote(fields: dict, base: Path) -> dict:
    source = fields.get("source", "")
    span = fields.get("text", "")
    if not source or not span:
        return _outcome(
            "unverifiable",
            "no source named: the claim names no source, or no span",
        )
    path = Path(source).expanduser()
    if not path.is_absolute():
        path = base / path
    if not path.is_file():
        return _outcome(
            "unverifiable", f"the quoted source {source} cannot be read"
        )
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return _outcome(
            "unverifiable",
            f"the quoted source {source} cannot be read as UTF-8 text",
        )
    def collapse(value: str) -> str:
        return re.sub(r"\s+", " ", value).strip()

    if collapse(span) in collapse(text):
        return _outcome(
            "verified", f"the span stands in {source} as read"
        )
    return _outcome(
        "refuted", f"{source} reads whole and does not carry the span"
    )
