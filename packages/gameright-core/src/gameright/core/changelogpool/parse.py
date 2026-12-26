from __future__ import annotations
from pathlib import Path
from .entries import BUMPS, ENTRY_RE, Entry, EntryError, KINDS, Version, WORKING_RE, apply_bump, largest_bump, parse_version


def parse_entry(name: str, text: str, *, require_kind: bool = True) -> Entry:
    """Parse one entry file's contents. Raises EntryError if malformed.

    Format: ``key: value`` header lines (``bump``, ``ship`` and
    ``kind`` required; ``reset`` optional), a blank line, then the
    plain-words summary. ``kind`` is the entry's Keep-a-Changelog
    category (issue #850): the assembled file groups under it, so
    an entry that declares none cannot be assembled honestly.
    The one tolerance is the migration's: a reader judging a
    standing record written before the category existed (the
    base side of a change check, a landed pool's labels) passes
    ``require_kind=False`` and gets the entry with ``kind``
    None — the absence is named where the record is judged as
    a pool (see load_entries), never silently filled in.
    """
    match = ENTRY_RE.match(name)
    if match:
        label: Version | None = Version(*(int(part) for part in match.groups()[:3]))
        slug = match.group(4)
    else:
        working = WORKING_RE.match(name)
        if not working:
            raise EntryError(
                f"{name}: filename must be M.m.p-<slug>.md "
                "(e.g. 0.2.0-my-change.md), or the versionless working "
                "name next-<slug>.md an entry in flight carries until "
                "the landing step assigns its number"
            )
        label = None
        slug = working.group(1)
    lines = text.splitlines()
    header: dict[str, str] = {}
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            break
        key, sep, value = line.partition(":")
        if not sep or key.strip() not in ("bump", "ship", "reset", "kind"):
            break
        header[key.strip()] = value.strip()
        index += 1
    summary = "\n".join(lines[index:]).strip()
    bump = header.get("bump", "")
    if bump not in BUMPS:
        raise EntryError(f"{name}: header needs 'bump: major|minor|patch'")
    ship_raw = header.get("ship", "")
    if ship_raw not in ("yes", "no"):
        raise EntryError(f"{name}: header needs 'ship: yes|no'")
    kind = header.get("kind", "")
    if kind not in KINDS:
        if kind or require_kind:
            raise EntryError(
                f"{name}: header needs 'kind: added|changed|deprecated|"
                "removed|fixed|security' — the entry's Keep-a-Changelog "
                "category, the group its summary stands under in the "
                "assembled file. Entries written before the category "
                "existed gain one by classification: read the summary, "
                "name the kind of change it records, add the line"
            )
        kind = None
    reset = None
    if "reset" in header:
        try:
            reset = parse_version(header["reset"])
        except EntryError:
            raise EntryError(
                f"{name}: header 'reset' must be a version (e.g. reset: 0.1.0)"
            ) from None
    if not summary:
        raise EntryError(f"{name}: summary is empty")
    return Entry(
        name=name,
        label=label,
        slug=slug,
        bump=bump,
        ship=ship_raw == "yes",
        summary=summary,
        reset=reset,
        kind=kind,
    )


def load_entries(
    unreleased: Path, mode: str = "sequential", *, require_kind: bool = True
) -> tuple[list[Entry], list[str]]:
    """Parse every entry file in the unreleased folder.

    Returns (entries, problems): files that are not entries (README,
    .gitkeep) are skipped; files that look like entries but do not parse
    come back as problem strings, never an exception. A versionless
    working name is an entry only under the sequential, labelled
    and weekly modes — the default, declared above the mode section because this
    signature is evaluated before it; in a pooled pool, whose entries
    name the derived version, a working name comes back as a problem
    instead.

    ``require_kind`` is the category's migration tolerance (issue
    #850): a pool read to be judged or assembled requires every
    entry's ``kind:``; a pool read as a standing record (a base
    ref's pool, a landed pool's labels) tolerates the absence —
    the entry parses with ``kind`` None, and the absence is
    named by the surfaces that judge standing records
    (``standing_label_problems``) and refused by the ones that
    would render from the pool (assemble), never silently
    filled in.
    """
    entries: list[Entry] = []
    problems: list[str] = []
    if not unreleased.is_dir():
        return entries, problems
    for path in sorted(unreleased.iterdir()):
        if path.suffix != ".md" or path.name == "README.md":
            continue
        try:
            entry = parse_entry(
                path.name,
                path.read_text(encoding="utf-8"),
                require_kind=require_kind,
            )
        except EntryError as exc:
            problems.append(str(exc))
            continue
        except UnicodeDecodeError as exc:
            problems.append(f"{path.name}: not readable as UTF-8 ({exc})")
            continue
        except OSError as exc:
            problems.append(f"{path.name}: unreadable ({exc})")
            continue
        if entry.unlabelled and mode == "pooled":
            problems.append(
                f"{entry.name}: a versionless working name in a pooled "
                "pool — pooled entries name the derived version; the "
                "working name is the sequential mode's form, whose "
                "number the landing step assigns"
            )
            continue
        entries.append(entry)
    return entries, problems


def declared_version(entry: Entry) -> Version | None:
    """The version one entry declares for itself: its ``reset:``
    target when it carries one — a declaration wins outright, as
    it does in derivation — else the version its filename labels
    it for. A versionless working entry declares none (None): its
    number is the landing step's to assign, so no release's scope
    can be read off it. The release check scopes a release's
    leftover entries by this declaration (issue #152)."""
    return entry.reset if entry.reset is not None else entry.label


def declared_reset(entries: list[Entry]) -> Version | None:
    """The version-line restart target declared by a pool, if any.

    An entry carrying a ``reset: M.m.p`` header declares that its
    release restarts the version line at exactly that version instead
    of deriving one. Every declaration in the pool must agree.
    """
    targets = {entry.reset for entry in entries if entry.reset is not None}
    if len(targets) > 1:
        raise EntryError(
            "conflicting reset declarations: "
            + ", ".join(sorted(str(target) for target in targets))
        )
    return targets.pop() if targets else None


def next_version(base: Version, entries: list[Entry]) -> Version | None:
    """The version a pool releases as; None when nothing pends.

    A declared reset wins outright; otherwise the base raised by the
    largest pending bump.
    """
    bump = largest_bump([entry.bump for entry in entries])
    if bump is None:
        return None
    reset = declared_reset(entries)
    if reset is not None:
        return reset
    return apply_bump(base, bump)
