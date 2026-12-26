"""The documentation folder layout: one resolver for every reader.

A tree's documentation stands in four folders, one kind each:

- ``design`` — the single human- and machine-readable source of
  truth for the project's design, direction, and decisions.
- ``protocol`` — AGENTS.md routing and agent harness protocols.
- ``state`` — glance view of current codebase state and how it
  diverges from intended design, plus benchmark results.
- ``docs`` — one-off studies and one-shot setup guides outside
  the GameRight harness.

The folders are configurable. The tree declares them in the
``documentation:`` block of its routes file::

    documentation:
      container: documentation
      design: design
      protocol: protocol
      state: state
      docs: docs

``container`` is the folder that holds design, protocol and
state; an empty container (``""`` or ``.``) puts them at the
tree root. Each name is the folder's name inside the container
(``docs`` is named from the root unless it carries a slash).

A tree that declares nothing is detected: a ``documentation/``
folder holding any of the three means the default container;
a top-level ``design/`` or ``protocol/`` means the older
top-level layout, which keeps working unchanged; a tree with
neither takes the default container ``documentation``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CONTAINER = "documentation"
KINDS = ("design", "protocol", "state", "docs")
_CONTAINED = ("design", "protocol", "state")


@dataclass(frozen=True)
class Layout:
    container: str
    names: dict

    def folder(self, kind: str) -> str:
        """Root-relative folder of one kind, with forward slashes."""
        if kind not in KINDS:
            raise ValueError(f"unknown documentation kind: {kind}")
        name = self.names.get(kind, kind)
        if kind == "docs" or not self.container or "/" in name:
            return name
        return f"{self.container}/{name}"

    def rel(self, kind: str, *parts: str) -> str:
        tail = "/".join(p.strip("/") for p in parts if p)
        base = self.folder(kind)
        return f"{base}/{tail}" if tail else base

    def path(self, root: Path, kind: str, *parts: str) -> Path:
        return Path(root) / self.rel(kind, *parts)


def _routes_candidates(root: Path) -> list[Path]:
    root = Path(root)
    found = [
        root / "design" / "routes.yaml",
        root / DEFAULT_CONTAINER / "design" / "routes.yaml",
    ]
    holder = root / DEFAULT_CONTAINER
    if holder.is_dir():
        for child in sorted(holder.iterdir()):
            found.append(child / "routes.yaml")
    for child in sorted(root.iterdir()) if root.is_dir() else []:
        if child.is_dir() and child.name not in (".git", DEFAULT_CONTAINER):
            found.append(child / "routes.yaml")
    return found


def _declared(root: Path) -> dict:
    for candidate in _routes_candidates(root):
        if not candidate.is_file():
            continue
        try:
            text = candidate.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        if "documentation:" not in text and "version:" not in text:
            continue
        from .found import parse_routes

        block = parse_routes(text).get("documentation")
        if isinstance(block, dict):
            return block
        # The first routes file found is the tree's; stop there.
        if "doors:" in text or "boot:" in text:
            return {}
    return {}


def _detected_container(root: Path) -> str:
    root = Path(root)
    holder = root / DEFAULT_CONTAINER
    if holder.is_dir() and any((holder / k).is_dir() for k in _CONTAINED):
        return DEFAULT_CONTAINER
    if (root / "design").is_dir() or (root / "protocol").is_dir():
        return ""
    return DEFAULT_CONTAINER


def layout(root: Path) -> Layout:
    """The tree's documentation layout: declared, else detected."""
    block = _declared(Path(root))
    if "container" in block:
        container = str(block.get("container") or "").strip().strip("/")
        if container == ".":
            container = ""
    else:
        container = _detected_container(Path(root))
    names = {k: str(block.get(k) or k).strip().strip("/") or k for k in KINDS}
    return Layout(container, names)


def doc_dir(root: Path, kind: str) -> Path:
    return layout(root).path(root, kind)


def doc_rel(root: Path, kind: str, *parts: str) -> str:
    return layout(root).rel(kind, *parts)


def doc_path(root: Path, kind: str, *parts: str) -> Path:
    return layout(root).path(root, kind, *parts)


_PREFIX_RE = re.compile(r"(?<![\w./-])(design|protocol|state)/")


def relocate_text(root: Path, text: str) -> str:
    """Rewrite top-level ``design/``, ``protocol/`` and ``state/``
    path mentions in text to the tree's layout. Unchanged for a
    tree whose folders stand at the root under those names."""
    lay = layout(root)
    mapping = {k: lay.folder(k) for k in _CONTAINED}
    if all(mapping[k] == k for k in _CONTAINED):
        return text
    return _PREFIX_RE.sub(lambda m: mapping[m.group(1)] + "/", text)


def relocate_rel(root: Path, rel: str) -> str:
    """Map a canonical root-relative path (``design/...``) to the layout."""
    rel = rel.replace("\\", "/")
    for kind in _CONTAINED:
        if rel == kind or rel.startswith(kind + "/"):
            return layout(root).folder(kind) + rel[len(kind):]
    return rel


def tree_rel(root: Path, rel: str) -> str:
    """A canonical root-relative path (``design/routes.yaml``) as
    the tree's layout places it. Other paths come back unchanged."""
    return relocate_rel(root, str(rel))


def tree_path(root: Path, rel: str) -> Path:
    """``root / rel`` with a canonical documentation path placed
    where the tree's layout keeps it."""
    return Path(root) / tree_rel(root, rel)


def canonical_rel(root: Path, rel: str) -> str:
    """The inverse of ``relocate_rel``: a path as the layout places
    it, back to its canonical top-level form."""
    rel = str(rel).replace("\\", "/")
    lay = layout(root)
    for kind in _CONTAINED:
        folder = lay.folder(kind)
        if rel == folder or rel.startswith(folder + "/"):
            return kind + rel[len(folder):]
    return rel


def under(root: Path, rel: str, *prefixes: str) -> bool:
    """True when ``rel`` (root-relative, as the layout places it)
    starts with one of the canonical prefixes (``design/tasks/``)."""
    canon = canonical_rel(root, str(rel).replace("\\", "/"))
    return canon.startswith(tuple(prefixes))
