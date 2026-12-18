"""The record-append tool's format half (issue
#1049): the configuration a record file's format is
denominated in, the rendering of its templates, and
the denominated byte form its files are read and
written in — LF line endings, stated on every write,
a standing CRLF file refused rather than rewritten.
The append mechanics and the denomination they
stand under live in ``statusrecord.py``.
"""
from __future__ import annotations

import re
import tomllib
from datetime import datetime
from pathlib import Path

DEFAULT_HEADING = "## {date} — {title}"
DEFAULT_INDEX_LINE = "- {date} — {title}"
DEFAULT_INDEX_FILE = "INDEX.md"
_KEYS = {"heading", "index_line", "index_file", "index_heading"}
_PLACEHOLDERS = {"date", "title", "timestamp"}
_FOUND = re.compile(r"\{([^{}]*)\}")


class Refusal(Exception):
    """A plain-words refusal: the run fails, nothing written."""

    def __init__(self, slug: str, message: str) -> None:
        super().__init__(message)
        self.slug = slug
        self.message = message


def _template(fmt: dict, key: str, default: str) -> str:
    template = fmt.get(key, default)
    if not isinstance(template, str) or not template.strip():
        raise Refusal("bad-config", f"the format's {key} is not a non-empty string")
    names = set(_FOUND.findall(template))
    if not {"date", "title"} <= names or not names <= _PLACEHOLDERS:
        raise Refusal(
            "bad-template",
            f"the format's {key} template must name {{date}} and {{title}} "
            "and no placeholder beyond {date}, {title}, {timestamp}: "
            f"{template!r}",
        )
    return template


def load_format(config_path: str) -> dict:
    """The run's format: the config's denominations over the defaults."""
    fmt: dict = {}
    if config_path:
        path = Path(config_path)
        try:
            fmt = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
            raise Refusal("bad-config", f"the format config {path} does not read: {exc}")
        unknown = sorted(set(fmt) - _KEYS)
        if unknown:
            raise Refusal(
                "bad-config",
                "the format config names keys the tool does not denominate: "
                + ", ".join(unknown),
            )
        if "index_file" in fmt and "index_heading" in fmt:
            raise Refusal(
                "bad-config",
                "the format config names both index_file and index_heading; "
                "an index stands in exactly one place",
            )
    for key in ("index_file", "index_heading"):
        if key in fmt and not (isinstance(fmt[key], str) and fmt[key].strip()):
            raise Refusal("bad-config", f"the format's {key} is not a non-empty string")
    return {
        "heading": _template(fmt, "heading", DEFAULT_HEADING),
        "index_line": _template(fmt, "index_line", DEFAULT_INDEX_LINE),
        "index_file": fmt.get("index_file"),
        "index_heading": fmt.get("index_heading"),
    }


def render(template: str, date: str, title: str, stamp: str) -> str:
    return (
        template.replace("{date}", date)
        .replace("{title}", title)
        .replace("{timestamp}", stamp)
    )


def entry_date(raw: str) -> tuple[str, str]:
    """An ISO 8601 instant's calendar date, in its own offset as written."""
    stamp = raw.strip()
    try:
        parsed = datetime.fromisoformat(stamp)
    except ValueError:
        raise Refusal(
            "bad-timestamp",
            f"the timestamp {raw!r} is not an ISO 8601 instant the tool can date",
        )
    return parsed.date().isoformat(), stamp


def read_lines(path: Path) -> list[str] | None:
    """A file's lines, or None when it does not stand. CRLF refuses."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise Refusal("unreadable", f"{path} does not read: {exc}")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Refusal("unreadable", f"{path} is not UTF-8 text the tool can file into")
    if "\r" in text:
        raise Refusal(
            "crlf-standing",
            f"{path} carries CRLF line endings; the tool writes the LF form "
            "and does not rewrite a standing file's endings",
        )
    if not text:
        return []
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines


def write_lines(path: Path, lines: list[str]) -> None:
    """The denominated write form: LF endings, one final newline."""
    try:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    except OSError as exc:
        raise Refusal("unwritable", f"{path} does not take the write: {exc}")


def entry_lines(text: str) -> list[str]:
    """The entry's text as handed, line-wise, its edge blank lines trimmed."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        raise Refusal("empty-entry", "the entry's text is empty; nothing is filed")
    return lines
