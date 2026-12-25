from __future__ import annotations
import re
from pathlib import Path
from .jsonread import _number, extract_json
from .markdown import extract_markdown


_CLAIM_RE = re.compile(
    r"^(?:(?P<file>.+?)\s*::\s*)?(?P<name>.+?)"
    r"\s*=\s*(?P<figure>-?\d[\d,]*(?:\.\d+)?)\s*$"
)


def parse_claims(text: str) -> tuple[list[dict], list[dict]]:
    """(claims, malformed) from one claims file's text:
    ``<name> = <figure>`` per line, or ``<file> ::
    <name> = <figure>`` naming the figure in one source
    file. Blank lines and ``#`` comments are skipped; a
    line in neither form is malformed, named with its
    line — never guessed into a claim."""
    claims: list[dict] = []
    malformed: list[dict] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = _CLAIM_RE.match(line)
        if not match:
            malformed.append(
                {
                    "kind": "malformed-claim",
                    "detail": (
                        f"claims line {lineno} does not parse "
                        f"({line!r}) — a claim line is "
                        "'<name> = <figure>', or '<file> :: "
                        "<name> = <figure>'"
                    ),
                }
            )
            continue
        claims.append(
            {
                "file": (match.group("file") or "").strip(),
                "name": match.group("name").strip(),
                "figure": _number(match.group("figure")),
                "line": lineno,
            }
        )
    return claims, malformed


def _read_source(path: Path) -> dict:
    """One source's read: its figures, extracted in the
    source's own shape — JSON for a ``.json`` file,
    markdown otherwise — or the problem that left it
    unread, named. A markdown source's
    self-disagreements ride on the record beside its
    figures."""
    record: dict = {"path": str(path), "figures": [], "problem": ""}
    if not path.is_file():
        record["problem"] = "the path is not a file"
        return record
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        record["problem"] = "the file cannot be read as UTF-8 text"
        return record
    if path.suffix.lower() == ".json":
        try:
            figures = extract_json(text)
        except ValueError:
            record["problem"] = "the file does not parse as JSON"
            return record
        record["figures"] = figures
        return record
    figures, disagreements = extract_markdown(text)
    record["figures"] = figures
    record["self_disagreements"] = disagreements
    return record
