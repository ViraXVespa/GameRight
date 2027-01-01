"""word-ban — a tree's declared banned words, censused in
its hand text (issue #1900).

Split out of ``prove.py`` along the check boundaries (issue
#307); the standing form of the grep-and-hand-pass scrubs
this repo's banned word family kept needing (issues #1678,
#1795, #1840) — each swept once, nothing stood watch.

The check censuses a tree's hand text against the banned
classes the tree declares in ``design/word-ban.toml`` and
fails on an occurrence in judged text. A class is a name
(what a hit prints) plus needles — substrings matched
case-insensitively, each a literal or a list of fragments
joined at load, exactly as message-scan (issue #839) carries
its armed classes: the refused strings are never written
literally in this module, its tests, its docs, or its
output, and a hit names its class and file only.

The scope stands here, on the check's own face; the tree's
config carries it as data:

- **Judged**: hand text — source, docs, design records,
  tests, fragments — read whole. A file that does not
  decode as UTF-8 is not text: counted as skipped.
- **Carried** (GR #3037): the census reads the files the
  repository carries (``trackedfiles.repo_files`` —
  tracked, plus new files not yet added; never an ignored
  file), so machine-written standing copies — a render's
  output, an install's build copies — are never read as
  hand text: they are set aside and counted, derived
  content judged at their sources. A tree git cannot
  list is walked whole, as before.
- **Excluded** (the config's ``excludes``, never read):
  banked baseline records (data the derivation banks, not
  prose — a hand cure falsifies them), shipped changelog
  history, benchmark records and subject trees, generated
  surfaces (derived content, judged at their sources).
- **Reported** (a class's ``reports`` terrains): ground a
  standing card owns — censused and printed under that
  ground, never failing here. This tree reports the
  packages' tests alone, GR #1841's census ground: the
  tests carry the family's words as specimens under test,
  visible to the census, not taxed as this check's
  failure. Every other surface is judged — the signal
  manual included, since GR #1841's machinery act.

A class may carry a ``reason``: why it stands on the list,
in plain words, for whoever finds the list or trips the
class — a failure prints the failing classes' reasons
beside the verdict, so the writer reads what to say
instead at the moment it costs them.

A class with no ``judges`` patterns judges every in-scope
path outside its ``reports``. A tree declaring no classes
is an INFO, never a vacuous pass. A malformed config
refuses in plain words and judges nothing.
"""
from __future__ import annotations

import fnmatch
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from gameright.core.found import Found, _fail, _missing_root, _pass

from .trackedfiles import repo_files

# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ("stale",)}


WORD_BAN_CONFIG = "design/word-ban.toml"


@dataclass(frozen=True)
class WordClass:
    """One banned class: the name a hit prints, its needles
    (assembled before they stand here), its terrains —
    ``judges`` patterns over tree-relative paths (empty judges
    every in-scope path), ``reports`` census-only — and its
    ``reason``: why it stands on the list, in plain words,
    empty when the class declares none."""

    name: str
    needles: tuple[str, ...] = ()
    judges: tuple[str, ...] = ()
    reports: tuple[str, ...] = ()
    reason: str = ""

    def count(self, text: str, lowered: str | None = None) -> int:
        """The class's hits in ``text``. A caller that already
        holds the text's lowering threads it as ``lowered``
        (the census lowers each file once for every class);
        the count then stands from the threaded lowering and
        derives no second one."""
        low = text.lower() if lowered is None else lowered
        return sum(low.count(needle) for needle in self.needles)


def _matches(path: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatchcase(path, pat) for pat in patterns)


# --- the tree's declaration: design/word-ban.toml ---


def _needle(raw: object, where: str, problems: list[str]) -> str | None:
    """One needle: a literal string, or a non-empty list of
    fragments joined at load. Anything else is a problem."""
    if isinstance(raw, str):
        return raw.lower()
    if isinstance(raw, list) and raw and all(isinstance(p, str) for p in raw):
        return "".join(raw).lower()
    problems.append(f"{where}: a needle is a string, or a fragment list to join; got {type(raw).__name__}.")
    return None


def _patterns(raw: object, key: str, where: str, problems: list[str]) -> tuple[str, ...]:
    if raw is None:
        return ()
    if isinstance(raw, list) and all(isinstance(p, str) and p for p in raw):
        return tuple(raw)
    problems.append(f"{where}: {key} is a list of path-pattern strings.")
    return ()


def _class(raw: object, index: int, problems: list[str]) -> WordClass | None:
    where = f"class #{index + 1}"
    if not isinstance(raw, dict):
        problems.append(f"{where}: a class is a table with a name and its needles.")
        return None
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        problems.append(f"{where}: a class carries a non-empty name.")
        return None
    where = f"class {name!r}"
    needles: list[str] = []
    for raw_needle in raw.get("needles", []):
        needle = _needle(raw_needle, where, problems)
        if needle:
            needles.append(needle)
    if not needles:
        problems.append(f"{where}: a class with no needles judges nothing.")
        return None
    reason = raw.get("reason", "")
    if not isinstance(reason, str):
        problems.append(f"{where}: a reason is a plain-words string.")
        reason = ""
    return WordClass(
        name,
        needles=tuple(needles),
        judges=_patterns(raw.get("judges"), "judges", where, problems),
        reports=_patterns(raw.get("reports"), "reports", where, problems),
        reason=reason,
    )


def load_config(path: Path) -> tuple[tuple[WordClass, ...], tuple[str, ...], list[str]]:
    """(classes, excludes, problems) from a tree's config. On
    any problem the classes are unusable as a whole — the
    caller refuses rather than judging on a partial list."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return (), (), [f"{path.name} could not be read as TOML: {exc}."]
    problems: list[str] = []
    excludes = _patterns(data.get("excludes"), "excludes", "the config", problems)
    classes: list[WordClass] = []
    raw_classes = data.get("class", [])
    if not isinstance(raw_classes, list):
        problems.append("class entries stand as [[class]] tables; one table is not a list.")
        raw_classes = []
    for index, raw in enumerate(raw_classes):
        entry = _class(raw, index, problems)
        if entry is not None:
            classes.append(entry)
    return tuple(classes), excludes, problems


# --- the census ---


def _walk(
    root: Path,
    excludes: tuple[str, ...],
    carried: set[str] | None = None,
) -> tuple[list[tuple[str, str]], int, int]:
    """(files, skipped, uncarried): (relative path, text)
    per text file in scope; the count set aside as excluded
    or not text; and the count standing in the tree but not
    carried by it (ignored — derived or machine-written),
    set aside unread when ``carried`` stands."""
    files: list[tuple[str, str]] = []
    skipped = 0
    uncarried = 0
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root).as_posix()
        kept = []
        for name in sorted(dirnames):
            rel = name if rel_dir == "." else f"{rel_dir}/{name}"
            if name == ".git" or _matches(rel + "/_", excludes):
                skipped += 1
            else:
                kept.append(name)
        dirnames[:] = kept
        for name in sorted(filenames):
            rel = name if rel_dir == "." else f"{rel_dir}/{name}"
            if carried is not None and rel not in carried:
                uncarried += 1
                continue
            if _matches(rel, excludes):
                skipped += 1
                continue
            try:
                text = (Path(dirpath) / name).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                skipped += 1
                continue
            files.append((rel, text))
    return files, skipped, uncarried


def _info(*lines: str) -> Found:
    return Found(
        lines=list(lines),
        status="INFO",
        fields={"checked": 0, "hits": 0, "reported": 0, "classes": 0},
    )


def word_ban(root: Path, config_arg: str | None) -> Found:
    """Census a tree's hand text against its declared banned
    classes: an occurrence in judged text fails, one on
    reported ground is printed under that ground, and the
    excluded terrains are never read."""
    if not root.is_dir():
        return _missing_root(root, "hand text")
    config_path: Path | None = None
    if config_arg:
        config_path = Path(config_arg)
        if not config_path.is_absolute():
            config_path = root / config_path
        if not config_path.is_file():
            return _fail(
                [f"Config not found: {config_path} is not a file. Nothing was judged."],
                error="config-missing",
            )
    else:
        standing = root / WORD_BAN_CONFIG
        if standing.is_file():
            config_path = standing
    if config_path is None:
        return _info(
            f"word-ban: no {WORD_BAN_CONFIG} stands in {root}; no classes are declared.",
            "No census was taken — a tree declares its banned classes there first.",
        )
    classes, excludes, problems = load_config(config_path)
    if problems:
        return _fail(
            [f"The banned-class config at {config_path} does not stand:"]
            + [f"  {problem}" for problem in problems]
            + ["Nothing was judged: a partial banned list at work is worse than no verdict."],
            error="config-invalid",
        )
    if not classes:
        return _info(f"word-ban: the config at {config_path} declares no classes; no census was taken.")

    carried = repo_files(root)
    files, skipped, uncarried = _walk(root, excludes, carried)
    lines = [f"word-ban: {len(files)} text file(s) censused against {len(classes)} class(es); {skipped} set aside."]
    if uncarried:
        lines.append(
            f"  {uncarried} file(s) stand in the tree but are not carried by it "
            "(ignored — derived or machine-written); set aside, judged at their sources."
        )
    judged_hits = 0
    judged_files = 0
    reported_hits = 0
    failed_classes: list[WordClass] = []
    for rel, text in files:
        file_judged = False
        lowered = text.lower()
        for entry in classes:
            hits = entry.count(text, lowered)
            if not hits:
                continue
            if _matches(rel, entry.reports):
                reported_hits += hits
                lines.append(f"  reported, not judged here: {rel} — {hits} occurrence(s): {entry.name}")
            elif not entry.judges or _matches(rel, entry.judges):
                judged_hits += hits
                file_judged = True
                if entry not in failed_classes:
                    failed_classes.append(entry)
                lines.append(f"  {rel} — {hits} occurrence(s): {entry.name}")
        if file_judged:
            judged_files += 1
    fields = {
        "checked": len(files),
        "hits": judged_hits,
        "files": judged_files,
        "reported": reported_hits,
        "classes": len(classes),
    }
    if judged_hits:
        lines.append(f"{judged_hits} occurrence(s) in judged hand text across {judged_files} file(s) — rewrite in the plain forms.")
        for entry in failed_classes:
            if entry.reason:
                lines.append(f"  {entry.name}: {entry.reason}")
        return _fail(lines, **fields)
    lines.append("Clean in judged hand text" + (f"; {reported_hits} occurrence(s) on reported ground, above." if reported_hits else "."))
    return _pass(lines, **fields)
