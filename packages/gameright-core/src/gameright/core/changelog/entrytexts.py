from __future__ import annotations
from pathlib import Path
from ..changelogpool import Entry
from .gitread import _git_show_batch
from .headings import UNRELEASED_REL


def entry_texts(
    root: Path,
    unreleased: Path,
    base_ref: str | None,
    removed: list[Entry],
    touched: list[Entry],
    entry_pairs: list[tuple[str, str]],
) -> tuple[dict[str, str], dict[str, str]]:
    """The raw entry texts a change set carries, as
    (base_entry_texts, pending_entry_texts)."""
    # The raw texts a pool assignment's byte-exactness is judged on
    # (#857): the deleted entries' texts at the base (one batched read,
    # paid only when a change deletes entries at all) and the touched
    # entries' texts in the new tree. A text git or the disk cannot
    # produce is simply absent — the assignment judge reads an absent
    # text as an uncertifiable rename and refuses, never as a match.
    base_entry_texts: dict[str, str] = {}
    if base_ref and removed:
        removed_texts = _git_show_batch(
            root,
            base_ref,
            [f"{UNRELEASED_REL}/{entry.name}" for entry in removed],
        )
        base_entry_texts = {
            entry.name: removed_texts[f"{UNRELEASED_REL}/{entry.name}"]
            for entry in removed
            if removed_texts[f"{UNRELEASED_REL}/{entry.name}"] is not None
        }
    pending_entry_texts: dict[str, str] = {}
    # The texts are read for every entry path the diff adds or modifies,
    # straight from the tree — never only for the entries that parsed.
    # The pool-assignment judge (issue #857) weighs a rename target's
    # bytes whether or not the entry parses under the header rules of
    # the day: a standing entry written before a header existed (the
    # kind: category, issue #850) drops out of the parsed pool, and a
    # judge fed only the parsed projection would refuse the exact
    # assignment it exists to certify (issue #861).
    text_names = {entry.name for entry in touched} | {
        path.rsplit("/", 1)[-1]
        for status, path in entry_pairs
        if status in ("A", "M")
    }
    for name in text_names:
        try:
            pending_entry_texts[name] = (unreleased / name).read_text(
                encoding="utf-8"
            )
        except (OSError, UnicodeDecodeError):
            continue

    return base_entry_texts, pending_entry_texts
