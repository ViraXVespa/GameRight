from __future__ import annotations
import subprocess
from pathlib import Path
from ..changelogpool import (
    BUMPS,
    ENTRY_RE,
    KINDS,
    Entry,
    EntryError,
    Version,
    apply_bump,
    declared_reset,
    declared_version,
    is_working_name,
    largest_bump,
    load_entries,
    next_version,
    parse_entry,
    parse_mode_declaration,
    parse_version,
    read_entries_toggle,
    read_mode,
)
from ..found import _gh_json, _git, _root, git_stand_down
from .headings import CHANGELOG_REL, PYPROJECT_REL, UNRELEASED_REL
from .versionfiles import read_version_file


# --- gathering (git + files); the handler's side of the module -------------


def _git_text(root: Path, *args: str) -> str | None:
    """One git read's stdout, or None on any failure — the shared
    runner (found._git) under this module's historical contract,
    keeping its 30-second fuse via the runner's timeout parameter
    (issue #288)."""
    code, out, _err = _git(root, *args, timeout=30)
    return out if code == 0 else None


def git_tags(root: Path) -> list[str]:
    out = _git_text(root, "tag", "--list", "v*")
    return out.split() if out else []


def _git_show(root: Path, ref: str, rel: str) -> str | None:
    return _git_text(root, "show", f"{ref}:{rel}")


def _decode_git_bytes(raw: bytes) -> str | None:
    """Decode one git read's raw bytes as file content, under
    this module's own stated form: changelog content is UTF-8
    (the local read's law — a non-UTF-8 file is a hand-authoring
    accident, refused plainly there), with stored CRLF/CR line
    endings read as LF (universal newlines). A blob that does
    not decode is a text git cannot produce: None, on the
    batch's contract — never a traceback, and never a
    locale-mangled reading. (The shared runner's locale
    presentation governs command output — names and listings —
    not file content; on a cp1252-locale host it rewrote UTF-8
    summaries char by char, the #946 witness loop's fifth
    class.)"""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _git_show_batch(
    root: Path, ref: str, rels: list[str]
) -> dict[str, str | None]:
    """Read many files at one git ref in a single subprocess.

    ``git cat-file --batch`` answers every ``<ref>:<path>`` query in
    one process; the per-file ``git show`` loop this replaces priced
    the check's base read at ~3.5 minutes of CPU on a few hundred
    entries (issue #565). The contract mirrors ``_git_show`` per
    file — the text, or None when git cannot produce it — under the
    same 30-second fuse. A non-blob path (a tree) falls back to the
    per-file read: its output for a tree is git's own rendering.
    """
    texts: dict[str, str | None] = dict.fromkeys(rels)
    if not rels:
        return texts
    query = "".join(f"{ref}:{rel}\n" for rel in rels)
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "cat-file", "--batch"],
            input=query.encode(),
            capture_output=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return texts
    if proc.returncode != 0:
        return texts
    data, pos = proc.stdout, 0
    for rel in rels:
        end = data.find(b"\n", pos)
        if end < 0:
            break
        line = data[pos:end]
        pos = end + 1
        if line.endswith((b" missing", b" ambiguous")):
            continue  # git cannot produce this path: None stands.
        header = line.split(b" ")
        if len(header) != 3:
            break  # an answer shape this reader does not know.
        try:
            size = int(header[2])
        except ValueError:
            break
        raw, pos = data[pos:pos + size], pos + size + 1
        if len(raw) < size:
            break
        texts[rel] = (
            _decode_git_bytes(raw)
            if header[1] == b"blob"
            else _git_show(root, ref, rel)
        )
    return texts


def _require_base_ref(root: Path, base_ref: str) -> None:
    """Refuse an explicitly given base ref git cannot resolve.

    The check command verifies this in EVERY mode: in local mode
    (no --diff/--range) the ref is otherwise never consulted, so a
    garbage ref used to pass silently — the caller believed the
    check was anchored to that ref and nothing was (round-19
    audit F2)."""
    if _git_text(root, "rev-parse", "--verify", "--quiet", f"{base_ref}^{{commit}}") is None:
        raise EntryError(
            f"git could not read the base ref {base_ref!r} in {root}."
        )


def _base_is_ancestor(root: Path, base_ref: str) -> bool:
    """Whether the base ref's tip stands in HEAD's own history:
    the landing head's mark (GR #2306). When it stands, the
    merge-base of the range the check judges is the base tip
    itself, so the base chain the gather reads is the chain the
    head stands on and no landing can slip between the read and
    the head. The is-ancestor exit code is the answer (0 yes,
    1 no); an unreadable ref or head reads as no — the shape
    stands down and the standing refusals speak for the set."""
    code, _out, _err = _git(
        root, "merge-base", "--is-ancestor", base_ref, "HEAD",
        timeout=30,
    )
    return code == 0


def _base_pool(
    root: Path, base_ref: str
) -> tuple[set[str], list[Entry], str, list[str]]:
    """The base side of a derivation, read from one git ref: the
    pending entries standing at the ref (their names, and the ones
    that parse), the ref's CHANGELOG.md text, and the parse
    problems its entries carry — named as the gather names them.
    The batched read (#565) keeps the ref's whole pool at one git
    call. An unreadable ref raises EntryError: an empty base
    silently adopted would change every verdict derived from it.
    This is the anchored pool — the base the change check judges
    a change set against, and the pool ``next --base-ref`` derives
    from (#564)."""
    _require_base_ref(root, base_ref)
    problems: list[str] = []
    names: set[str] = set()
    listing = _git_text(
        root, "ls-tree", "--name-only", base_ref, UNRELEASED_REL + "/"
    )
    if listing:
        names = {
            line.strip().rsplit("/", 1)[-1]
            for line in listing.splitlines()
            if line.strip().endswith(".md") and "README" not in line
        }
    texts = _git_show_batch(
        root,
        base_ref,
        [f"{UNRELEASED_REL}/{name}" for name in sorted(names)] + [CHANGELOG_REL],
    )
    entries: list[Entry] = []
    for name in sorted(names):
        text = texts[f"{UNRELEASED_REL}/{name}"]
        if text is None:
            continue
        try:
            # The base is a standing record: an entry written before
            # the kind: category existed parses under the migration
            # tolerance (kind None) — the check judges the change
            # against it, and the new tree's own entries are held
            # to the current format by the working-side read.
            entries.append(parse_entry(name, text, require_kind=False))
        except EntryError as exc:
            problems.append(f"(at base) {exc}")
    return names, entries, texts[CHANGELOG_REL] or "", problems


def _package_version(root: Path) -> Version | None:
    pyproject = root / PYPROJECT_REL
    if not pyproject.is_file():
        return None
    return read_version_file(pyproject)
