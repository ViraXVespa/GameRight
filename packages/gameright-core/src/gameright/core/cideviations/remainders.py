from __future__ import annotations
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from ..doclayout import tree_path
from .entries import DECLARATIONS_REL


_REMAINDER_KEYS = {"file", "kind", "reason"}


_WORKFLOW_PATH_RE = re.compile(r"^\.github/workflows/[A-Za-z0-9._-]+\.yml$")


@dataclass(frozen=True)
class Remainder:
    """One declared remainder (issue #1734): a hand-owned
    workflow standing outside the generated set, its class
    in the tree's own words, and what stands there and
    why — the register's account of the remainder, so a
    hand-owned workflow that interacts with the generated
    form stands named in the register and not only in its
    own header.
    """

    file: str
    kind: str
    reason: str

    def describe(self) -> str:
        """The record in one line, for the read's face."""
        return f"{self.file} ({self.kind}) — {self.reason}"


def read_remainders(root: Path) -> tuple[list[Remainder], list[str]]:
    """(remainders, problems) for a tree's declaration file.

    The remainder half of :func:`read_deviations`' read:
    the same file, the same discipline — a tree with no
    declaration file declares no remainders, and a file
    that stands but cannot be read yields problems in
    plain words and no remainders, so the check refuses
    on the record it cannot read rather than judging
    against half of it.
    """
    path = tree_path(root, DECLARATIONS_REL)
    if not path.is_file():
        return [], []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        return [], [
            f"{DECLARATIONS_REL} could not be read as a "
            f"deviation declaration ({exc}), so the "
            "remainders it records cannot be told from it."
        ]
    entries = data.get("remainder", [])
    if not isinstance(entries, list):
        return [], [
            f"{DECLARATIONS_REL} declares its remainders "
            "in a shape the declaration does not carry "
            "(remainder is not a list of tables), so the "
            "remainders it records cannot be told from it."
        ]
    problems: list[str] = []
    remainders: list[Remainder] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries, start=1):
        where = f"{DECLARATIONS_REL} remainder entry {index}"
        if not isinstance(entry, dict):
            problems.append(
                f"{where} is not a table, so the remainder "
                "it means to record cannot be told from it."
            )
            continue
        for key in entry:
            if key not in _REMAINDER_KEYS:
                problems.append(
                    f"{where} carries a {key!r} key the "
                    "declaration's shape does not carry "
                    "(file, kind and reason are its keys), "
                    "so the record cannot be read as written."
                )
        file = entry.get("file")
        if not isinstance(file, str) or not _WORKFLOW_PATH_RE.match(
            file.strip()
        ):
            problems.append(
                f"{where} names no workflow file the "
                f"declaration can carry (file is {file!r}; "
                "write the workflow's path, as it stands "
                "under .github/workflows/)."
            )
            continue
        kind = entry.get("kind")
        if not isinstance(kind, str) or not kind.strip():
            problems.append(
                f"{where} (file {file.strip()}) records no "
                "kind; a remainder names its class — the "
                "trigger class, the hand-owned form — so "
                "an entry without its kind is not a record."
            )
            continue
        reason = entry.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            problems.append(
                f"{where} (file {file.strip()}) records no "
                "reason; a remainder names what stands "
                "there and why, so an entry without its "
                "reason is not a record."
            )
            continue
        if file.strip() in seen:
            problems.append(
                f"{where} declares {file.strip()} a second "
                "time; one workflow carries one remainder "
                "record, so the record contradicts itself."
            )
            continue
        seen.add(file.strip())
        remainders.append(
            Remainder(
                file=file.strip(),
                kind=" ".join(kind.split()),
                reason=" ".join(reason.split()),
            )
        )
    if problems:
        return [], problems
    return remainders, []


def judge_remainders(
    root: Path, remainders: list[Remainder]
) -> tuple[list[str], list[Remainder], str | None]:
    """The drift read's remainder judgement (issue #1734):
    each declared remainder's file must stand in the
    tree. Returns (lines, in-effect remainders, error):
    the records in effect are named on the read's face
    with their kinds and reasons, and a record whose file
    has gone is a named stale finding — the register and
    the files agree, or the read says where they do not.
    """
    lines: list[str] = []
    in_effect: list[Remainder] = []
    error: str | None = None
    for remainder in remainders:
        if (root / remainder.file).is_file():
            in_effect.append(remainder)
        else:
            lines.append(
                f"declared remainder cannot stand: "
                f"{remainder.describe()} — that file does "
                "not stand under this tree, so there is no "
                f"remainder on it to record. Remove the "
                f"declaration from {DECLARATIONS_REL}."
            )
            error = error or "remainder-stale"
    if in_effect:
        lines.append(
            "The tree's declared remainders stand in its "
            f"register ({DECLARATIONS_REL}):"
        )
        lines += [
            f"  declared remainder: {remainder.describe()}"
            for remainder in in_effect
        ]
    return lines, in_effect, error
