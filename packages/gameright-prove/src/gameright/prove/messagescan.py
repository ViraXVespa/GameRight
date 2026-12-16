"""message-scan — commit messages judged for armed strings (issue #839).

Split out of ``prove.py`` along the check boundaries (issue
#307); the generic answer to DepthDriver's local
``tools/message_scan.py``, which this check replaces.

A commit message is a public surface with one armed reader: the
CI host reads the head commit's message for skip directives —
the bracketed verb/target forms and the checks trailer — and
suppresses every workflow run when one stands there, while the
suppressed state reads green. The directive is an unauthenticated
off-switch that travels in ordinary prose, so this scan refuses
it before it lands or publishes, alongside whatever private
strings an adopter's own history must not carry.

The refused strings are never written literally in this module,
its tests, its docs, or its output: the built-in classes are
assembled at runtime from fragments, and a hit names its class
only — never the string. A report that must quote a carrying
text (a commit's subject, say) quotes it through :func:`redact`,
so the report does not become a fresh carrier. A future edit
that needs a literal to make a test pass has misunderstood the
tool.

The registry is the extension point, and it is per-adopter data:
a class is a name (the description a hit prints) plus its
needles — substrings matched case-insensitively — and line
patterns for the forms that only count standing as a line. The
built-in registry carries the CI-skip directive in its bracketed
and trailer forms, the census evidence from the replaced tool.
An adopter adds its own classes in ``design/message-scan.toml``:

    include_defaults = true        # optional; the built-ins judge

    [[class]]
    name = "the adopter's own class"
    needles = ["a literal the adopter keeps in its own config",
               ["frag", "ments joined at load"]]
    line_patterns = ["^a regex the class stands as$"]

A needle given as a list is joined from its fragments at load,
so a public tree can carry a class without the literal ever
standing in it — the same construction the built-ins use. A
malformed config refuses in plain words and judges nothing: a
partial armed list silently at work is worse than no verdict.
"""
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


# --------------------------------------------------------------------------
# the adopter config — design/message-scan.toml
# --------------------------------------------------------------------------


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


# --------------------------------------------------------------------------
# the history read
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# the check
# --------------------------------------------------------------------------


def message_scan(root: Path, range_arg: str | None, config_arg: str | None) -> Found:
    """Judge the commit messages of a git range against the armed
    classes: the built-ins plus the tree's own, when it declares
    them. The verdict is named per commit; a hit names its class
    only, and a carrying subject is quoted redacted."""
    if not root.is_dir():
        return _missing_root(root, "commit messages")
    # The range is a git log revwalk spec, used verbatim when one
    # is named. With none named, the head commit alone is judged —
    # the pre-PR gate shape: the armed reader reads the head
    # commit's message, so the gate scans exactly that message.
    given = (range_arg or "").strip()
    rng = given or "HEAD"
    spec = [given] if given else ["-1", "HEAD"]

    config_path: Path | None = None
    if config_arg:
        config_path = Path(config_arg)
        if not config_path.is_absolute():
            config_path = root / config_path
        if not config_path.is_file():
            return _fail(
                [
                    f"Config not found: {config_path} is not a file. "
                    "Nothing was judged — an armed list that cannot be "
                    "read must not silently judge as the built-ins alone."
                ],
                error="config-missing",
                range=rng,
            )
    else:
        standing = root / MESSAGE_SCAN_CONFIG
        if standing.is_file():
            config_path = standing

    classes: list[Refusal] = []
    config_classes: tuple[Refusal, ...] = ()
    include_defaults = True
    if config_path is not None:
        config_classes, include_defaults, problems = load_config_classes(config_path)
        if problems:
            return _fail(
                [f"The armed-class config at {config_path} does not stand:"]
                + [f"  {problem}" for problem in problems]
                + ["Nothing was judged: a partial armed list silently at work is worse than no verdict."],
                error="config-invalid",
                range=rng,
            )
    if include_defaults:
        classes.extend(default_classes())
    classes.extend(config_classes)
    registry = tuple(classes)

    if config_path is not None:
        source = (
            f"{len(registry)} class(es): {len(registry) - len(config_classes)} built-in, "
            f"{len(config_classes)} from {_rel_config(root, config_path)}"
        )
    else:
        source = (
            f"{len(registry)} built-in class(es); no {MESSAGE_SCAN_CONFIG} stands, "
            "so no adopter classes judge"
        )

    commits, problem = _read_commits(root, spec, rng)
    if problem is not None:
        return _fail([problem], error="range-unreadable", range=rng)
    if not commits:
        return Found(
            lines=[
                f"message-scan: range {rng} named no commits in {root}; nothing was judged.",
                "An empty range is not a pass — name the range the change actually travels in.",
            ],
            status="INFO",
            fields={"checked": 0, "refused": 0, "hits": 0, "range": rng, "classes": len(registry)},
        )

    lines = [f"message-scan: {len(commits)} commit(s) in {rng} judged against {source}."]
    refused = 0
    hits = 0
    for sha, subject, message in commits:
        names = scan_message(message, registry)
        shown = _clip(redact(subject, registry)) if subject else "(no subject)"
        if names:
            refused += 1
            hits += len(names)
            lines.append(f"{sha[:12]} FAIL — {shown}")
            for name in names:
                lines.append(f"  refused: {name}")
        else:
            lines.append(f"{sha[:12]} PASS — {shown}")
    fields = {
        "checked": len(commits),
        "refused": refused,
        "hits": hits,
        "range": rng,
        "classes": len(registry),
    }
    if refused:
        lines.append(
            f"{refused} of {len(commits)} commit(s) carry refused classes; "
            "the messages must be rewritten before the history lands or publishes."
        )
        return _fail(lines, **fields)
    lines.append(f"All {len(commits)} commit(s) are clean of the {len(registry)} armed class(es).")
    return _pass(lines, **fields)


def _rel_config(root: Path, config_path: Path) -> str:
    try:
        return config_path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(config_path)
