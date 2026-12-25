from __future__ import annotations
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from gameright.core.found import Found, _clip, _fail, _git, _missing_root, _pass


MESSAGE_SCAN_CONFIG = "design/message-scan.toml"


# The words, in pieces. No assembled form stands in this file.
_VERB = "sk" + "ip"


_SHORT = "c" + "i"


_LONG = "act" + "ions"


_NEG = "n" + "o"


_FIELD = "che" + "cks"


_AFFIRM = "tr" + "ue"


def _bracketed_forms() -> tuple[str, ...]:
    """The bracketed directives: the verb before or after each
    target, plus the negated form over the short target."""
    bodies = []
    for target in (_SHORT, _LONG):
        bodies.append(_VERB + " " + target)
        bodies.append(target + " " + _VERB)
    bodies.append(_NEG + " " + _SHORT)
    return tuple("[" + body + "]" for body in bodies)


_TRAILER = re.compile(
    r"(?im)^[ \t]*" + re.escape(_VERB + "-" + _FIELD)
    + r"[ \t]*:[ \t]*" + re.escape(_AFFIRM) + r"[ \t]*$")


@dataclass(frozen=True)
class Refusal:
    """One refused class: the name a hit prints, and what it
    matches — needles assembled before they stand here, and line
    patterns for the forms that only count standing as a line."""

    name: str
    needles: tuple[str, ...] = ()
    line_patterns: tuple[re.Pattern, ...] = ()

    def hits(self, message: str) -> bool:
        low = message.lower()
        if any(needle in low for needle in self.needles):
            return True
        return any(pattern.search(message) for pattern in self.line_patterns)


def default_classes() -> tuple[Refusal, ...]:
    """The built-in registry: the CI-skip directive in its
    bracketed and trailer forms — the census evidence from the
    tool this check replaces, generic to any adopter whose CI
    host reads commit messages."""
    return (
        Refusal("CI-skip directive, bracketed form", needles=_bracketed_forms()),
        Refusal("CI-skip directive, trailer form", line_patterns=(_TRAILER,)),
    )


def scan_message(message: str, classes: tuple[Refusal, ...]) -> list[str]:
    """The names of the classes `message` carries, in registry
    order. The refused strings are never returned, printed or
    logged — a hit names its class only."""
    return [entry.name for entry in classes if entry.hits(message)]


def redact(text: str, classes: tuple[Refusal, ...]) -> str:
    """`text` with every refused span replaced by its class name
    in brackets — the only form in which a carrying text may be
    quoted: a report about a hit must not become a fresh carrier
    of the string it names."""
    out = text
    for entry in classes:
        marker = "<refused: " + entry.name + ">"
        for needle in entry.needles:
            out = re.sub(re.escape(needle), marker, out, flags=re.I)
        for pattern in entry.line_patterns:
            out = pattern.sub(marker, out)
    return out


def _config_needle(raw: object, where: str, problems: list[str]) -> str | None:
    """One needle from the config: a literal string, or a list of
    fragments joined at load. Anything else is a problem."""
    if isinstance(raw, str):
        return raw.lower()
    if isinstance(raw, list) and raw and all(isinstance(p, str) for p in raw):
        return "".join(raw).lower()
    problems.append(
        f"{where}: a needle is a string, or a non-empty list of "
        "fragment strings to join; got " + type(raw).__name__ + "."
    )
    return None


def _config_class(raw: object, index: int, problems: list[str]) -> Refusal | None:
    where = f"class #{index + 1}"
    if not isinstance(raw, dict):
        problems.append(f"{where}: a class is a table with a name and its needles or line patterns.")
        return None
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        problems.append(f"{where}: a class carries a non-empty name — the name is what a hit prints.")
        return None
    where = f"class {name!r}"
    needles: list[str] = []
    for raw_needle in raw.get("needles", []):
        needle = _config_needle(raw_needle, where, problems)
        if needle:
            needles.append(needle)
    patterns: list[re.Pattern] = []
    for raw_pattern in raw.get("line_patterns", []):
        if not isinstance(raw_pattern, str):
            problems.append(f"{where}: a line pattern is a regex string.")
            continue
        try:
            patterns.append(re.compile(raw_pattern, re.I | re.M))
        except re.error as exc:
            problems.append(f"{where}: line pattern does not compile: {exc}.")
    if not needles and not patterns:
        problems.append(f"{where}: a class with no needles and no line patterns judges nothing.")
        return None
    return Refusal(name, needles=tuple(needles), line_patterns=tuple(patterns))


def load_config_classes(path: Path) -> tuple[tuple[Refusal, ...], bool, list[str]]:
    """(classes, include_defaults, problems) read from an adopter
    config. On any problem the classes are unusable as a whole —
    the caller refuses rather than judging on a partial list."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return (), True, [f"{path.name} could not be read as TOML: {exc}."]
    problems: list[str] = []
    include_defaults = data.get("include_defaults", True)
    if not isinstance(include_defaults, bool):
        problems.append("include_defaults is true or false; anything else is not a ruling.")
        include_defaults = True
    classes: list[Refusal] = []
    raw_classes = data.get("class", [])
    if not isinstance(raw_classes, list):
        problems.append("class entries stand as [[class]] tables; a single table is not a list of classes.")
        raw_classes = []
    for index, raw in enumerate(raw_classes):
        entry = _config_class(raw, index, problems)
        if entry is not None:
            classes.append(entry)
    return tuple(classes), include_defaults, problems


_LOG_FORMAT = "--format=%H%x00%s%x00%B%x1e"


def _read_commits(
    root: Path, spec: list[str], label: str
) -> tuple[list[tuple[str, str, str]], str | None]:
    """(commits, problem) — (sha, subject, message) per commit the
    revwalk spec names, newest first, read through the shared git
    runner. A git refusal comes back as a plain-words problem."""
    code, out, err = _git(root, "log", _LOG_FORMAT, *spec)
    if code != 0:
        detail = (err or "").strip().splitlines()
        named = f": {detail[0]}" if detail else ""
        return [], (
            f"git log read no history for range {label!r} in {root}{named}. "
            "Name a range or rev this tree's history carries (a PR range "
            "like origin/main...HEAD, or HEAD for the head commit alone)."
        )
    commits: list[tuple[str, str, str]] = []
    for record in out.split("\x1e"):
        record = record.strip("\n")
        if not record.strip():
            continue
        parts = record.split("\x00", 2)
        if len(parts) != 3:
            continue
        sha, subject, message = parts
        commits.append((sha.strip(), subject.strip(), message))
    return commits, None
