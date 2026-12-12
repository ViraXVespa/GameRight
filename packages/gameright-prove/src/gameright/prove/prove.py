"""``gameright prove`` static checks, generic half: the engine-free checks.

Extracted from the root distribution's prove module (GameRight
reorganization, step 4) — the checks that ask their question of any
tree, with no Godot runtime:

    contracts   the CLI contract (demo: tool-cli) — every registered
                command's handler resolves, the CLI parser carries
                every command, MCP tool names are unique, help exists
    catalogs    catalog vs definitions (demo: tool-docs) — a tree's
                generated surfaces match the registry, and ``gameright ...``
                command references in its docs name real commands
    load-graph  design/routes.yaml vs the design docs it routes,
                and the design/protocol folder indexes vs the
                filesystem (demo: load-graph, its generic core)
    docs-size   the doc size sweep (demo: docs-size) — its --dupes
                mode is the repeated-sentence half of the demo's
                doc signal-to-noise sweep (issue #282): sentences
                standing in two or more docs, each a candidate for
                one canonical home
    file-cap    per-file-type size cap and duplicate basenames over
                the tree's code roots, the types declared as a
                ``file_types`` section in design/routes.yaml (or the
                python + gdscript defaults) — the generic answer to
                the Godot toolset's script-cap (issue #101)
    selftests   run a target repo's own selftests (demo: selftests)
    prove       diff-driven: pick the checks a change set needs, run
                them, one verdict (demo: prove) — the selection is
                the tree's own data where the tree declares it:
                design/prove_rules.yaml overrides the built-in
                default ruleset (issue #277), and under a declared
                ruleset a failing check's verdict line carries its
                failure class (drift / claim / stale — the demo's
                check_prove failure classes)

The prove group's Godot half lives in the Godot toolset
(``gameright.godot``, step 5): ``script-cap`` and the godot-qa
bridges (``dupes`` / ``unused``) in ``gameright.godot.prove``, and
the Godot-runtime gates (gd-load, import, smoke, warnscan, build)
in ``gameright.godot.gates``. The umbrella below still *selects*
script-cap (and gd-load, under ``--gates``) for .gd changes, but
both checks live on the Godot side, so it reaches them through a
lazy, optional import of ``gameright.godot`` — with the Godot
toolset absent they degrade to a plain-words INFO result, the same
shape as the godot-qa bridges' missing-package result. This package
stands on gameright-core alone; the Godot checks must not become a
hard dependency of it.

Rebuilt, not copied: the demo's modules lean on its boot/agent_log stack,
and several of its checks are married to that repo's own routing
machinery (citation budgets, parked jobs, boot chains). What carries
over is each check's *question*, asked generically of any tree passed
with ``--root``: a target that legitimately lacks the thing being
checked degrades to a plain-words INFO result with exit 0; real
violations are FAIL with exit 1. The builders are pure (tree in, lines
out) so they are testable without the CLI; the handlers at the bottom
are thin registry adapters.
"""
from __future__ import annotations

import fnmatch
import importlib
import json
import re
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

from gameright.core import generate as _generate
from gameright.core.registry import Registry, load_registry

from gameright.core.found import (
    FILE_CAP_BYTES,
    Found,
    _git,
    _missing_root,
    _rel,
    _root,
    _subset_scan_problem,
    _walk,
    band_floor,
    boot_budgets,
    boot_max,
    code_roots,
    conflicts_with,
    default_file_types,
    fetch_ban,
    file_types,
    parse_routes,
    read_routes,
    routes_jobs,
)

# The demo's docs-size default: docs at or over 8 KB are listed OVER.
DOCS_SIZE_BYTES = 8_000

# Doc folders whose size is not the sweep's business (demo: SIZE_SKIP).
DOC_SKIP_PREFIXES = ("design/changelog/", "design/refs/", "design/tasks/")


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


# --------------------------------------------------------------------------
# size baselines — the warnscan ratchet for the size checks (issue #283)
# --------------------------------------------------------------------------

# The demo's warnscan discipline, carried to the two size checks
# whose honest first run on a standing tree FAILs on debt the tree
# already carries: a committed JSON baseline records the standing
# over-cap / over-budget files with their byte sizes, and the check
# ratchets against it. A recorded file standing at exactly its
# recorded size is standing debt — listed in the check's rows as
# always, counted in its fields, but not a failure. Anything the
# baseline does not cover exactly is a failure: a file over the cap
# that the baseline never recorded (new debt), a recorded file that
# GREW past its recorded size (new debt on old debt), and a recorded
# entry that no longer stands — its file shrank under the cap,
# shrank but still stands over it, or vanished — which fails with
# the re-save remedy, so the baseline only ever shrinks
# (shrink-only: the doc-dupes allow file's stale-entry rule, the
# warnscan baseline's ratchet, one shape). No baseline file, no
# ratchet: the checks behave exactly as they did before it existed.
# The baseline is data in the tree, written by the check's own
# --save-baseline, never by hand-tuning the caps it ratchets
# against.

FILE_CAP_BASELINE = "design/file-cap-baseline.json"
DOCS_BASELINE = "design/docs-baseline.json"


def _load_size_baseline(root: Path, rel: str) -> tuple[dict[str, int] | None, str]:
    """({path: bytes} | None, problem) for a size baseline file.

    None entries means no baseline file stands at rel — the
    ratchet simply does not engage. A file that stands but cannot
    be read as a list of {"path", "bytes"} records is a problem
    in plain words: a broken baseline must never silently read
    as no baseline, or the ratchet would acquit nothing and the
    failure would look like new debt everywhere."""
    path = root / rel
    if not path.is_file():
        return None, ""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return None, f"the size baseline at {rel} could not be read: {exc}"
    if not isinstance(data, list):
        return None, (
            f"the size baseline at {rel} must be a JSON list of "
            '{"path", "bytes"} records, one per standing file'
        )
    entries: dict[str, int] = {}
    for index, entry in enumerate(data):
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("path"), str)
            or not entry.get("path")
            or not isinstance(entry.get("bytes"), int)
            or isinstance(entry.get("bytes"), bool)
        ):
            return None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"} record naming a file and its size'
            )
        entries[entry["path"]] = entry["bytes"]
    return entries, ""


def _write_size_baseline(root: Path, rel: str, over: dict[str, int]) -> None:
    """Write the standing over map as a baseline file: the records
    sorted by path, so the file diffs cleanly as debt is paid down."""
    payload = [{"path": path, "bytes": over[path]} for path in sorted(over)]
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _baseline_split(
    over: dict[str, int], baseline: dict[str, int]
) -> tuple[dict[str, int], dict[str, int], dict[str, int], dict[str, int]]:
    """(standing, new, grown, stale) of an over map against a baseline.

    standing: recorded, at exactly the recorded size. new: over,
    never recorded. grown: recorded, now larger than recorded.
    stale: recorded, but the file now stands smaller (still over
    or back under the cap) or is gone — the entry no longer
    stands, and the baseline must be re-saved to bank the shrink."""
    standing: dict[str, int] = {}
    new: dict[str, int] = {}
    grown: dict[str, int] = {}
    for path, size in over.items():
        recorded = baseline.get(path)
        if recorded is None:
            new[path] = size
        elif size == recorded:
            standing[path] = size
        elif size > recorded:
            grown[path] = size
    stale = {
        path: recorded
        for path, recorded in baseline.items()
        if over.get(path) is None or over[path] < recorded
    }
    return standing, new, grown, stale


def _baseline_fields(
    fields: dict,
    baseline_rel: str,
    standing: dict,
    new: dict,
    grown: dict,
    stale: dict,
) -> dict:
    """The fields both size checks (docs-size, file-cap) report
    once the baseline has judged the over map: the baseline
    named, the standing debt counted, the new and grown debt
    counted together as unbaselined, the stale records
    counted."""
    return {
        **fields,
        "baseline": baseline_rel,
        "baselined": len(standing),
        "unbaselined": len(new) + len(grown),
        "stale": len(stale),
    }


def _baseline_lines(
    check: str,
    rel: str,
    baseline: dict[str, int],
    standing: dict[str, int],
    new: dict[str, int],
    grown: dict[str, int],
    stale: dict[str, int],
    over: dict[str, int],
) -> list[str]:
    """The ratchet's report lines, shared by both size checks."""
    lines = [
        f"baseline: {rel} records {len(baseline)} standing file(s); "
        f"{len(standing)} stand as recorded"
    ]
    for path, size in sorted(new.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"NEW\t{size}\t{path} — over the limit and not in the baseline"
        )
    for path, size in sorted(grown.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"GREW\t{size}\t{path} — the baseline records "
            f"{baseline[path]} bytes; growth on baselined debt is new debt"
        )
    for path, recorded in sorted(stale.items()):
        now = over.get(path)
        now_desc = f"{now} bytes" if now is not None else "under the limit or gone"
        lines.append(
            f"STALE\t{path} — the baseline records {recorded} bytes, "
            f"the file now stands at {now_desc}"
        )
    if new or grown or stale:
        lines.append(
            "The baseline is the standing debt, not a pardon: pay the "
            "new debt down, or — after a deliberate change — re-save "
            f"it with: gameright prove {check} --save-baseline {rel}"
        )
    return lines


# --------------------------------------------------------------------------
# docs-size — the doc size sweep
# --------------------------------------------------------------------------


def _doc_files(root: Path) -> list[Path]:
    out: list[Path] = list(root.glob("*.md"))
    for base in ("design", "docs", ".grok/skills"):
        folder = root / base
        if folder.is_dir():
            out += list(folder.rglob("*.md"))
    result = []
    for path in out:
        if path.is_file() and not _rel(root, path).startswith(DOC_SKIP_PREFIXES):
            result.append(path)
    return sorted(set(result))


def _doc_tier(tiers: tuple, rel: str) -> tuple[str, int] | None:
    """The (name, limit) of the first declared tier whose path
    patterns match rel, or None when no tier claims the doc.

    First declared match wins: the declaration order is the
    semantics, so a specific tier named before a broad one
    judges the docs they share."""
    for name, tier_limit, patterns in tiers:
        if any(fnmatch.fnmatchcase(rel, pattern) for pattern in patterns):
            return name, tier_limit
    return None


def docs_size(
    root: Path,
    *,
    limit: int = DOCS_SIZE_BYTES,
    tiers: tuple = (),
    list_all: bool = False,
    baseline: str | None = None,
    save_baseline: str | None = None,
) -> Found:
    """List docs at or over the size limit, largest first (a sweep).

    With tiers declared (the tree's prove ruleset, issue #279),
    the sweep becomes a budget: each doc is judged under the
    first declared tier whose path patterns match it, at that
    tier's limit, and a doc no tier claims is judged under
    `limit` — the default tier. The check then FAILs while any
    doc stands over its budget and PASSes when every doc
    stands within its own, and each listed row names the tier
    it was judged under. Undeclared, the behaviour is exactly
    the long-standing sweep: one flat limit, an INFO listing.

    In tiers mode the verdict ratchets against a size baseline
    (issue #283; see the baseline section above): `baseline`
    names the file — None reads the conventional
    design/docs-baseline.json when it stands, "" disables the
    ratchet — and `save_baseline` writes the current over-budget
    map to the named file instead of judging against one. The
    flat sweep carries no baseline: an INFO listing fails
    nothing, so there is no verdict to ratchet."""
    if limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "limit names no byte size — every doc is at or over "
                "it, so the sweep would report the whole tree as "
                "over. Nothing was swept."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    for name, tier_limit, _patterns in tiers:
        if tier_limit < 0:
            return Found(
                lines=[
                    f"tier {name!r} declares a limit of {tier_limit}: "
                    "a negative limit names no byte size — every doc "
                    "in the tier is at or over it, so the budget "
                    "would report the whole tier as over. Nothing "
                    "was swept."
                ],
                status="FAIL",
                fields={
                    "error": "negative-tier-limit",
                    "tier": name,
                    "limit": tier_limit,
                },
            )
    if not root.is_dir():
        return _missing_root(root, "docs to size")
    files = _doc_files(root)
    if not files:
        return Found(
            lines=[
                f"No Markdown docs under {root} (root, design/, docs/, .grok/skills/).",
                "Docs-size sweeps a documented tree; this one has no docs to size.",
            ],
            fields={"files": 0, "over": 0},
        )
    rows = sorted(
        ((path.stat().st_size, _rel(root, path)) for path in files),
        key=lambda row: (-row[0], row[1]),
    )
    if not tiers:
        over_rows = [row for row in rows if row[0] >= limit]
        lines = [f"docs-size: {len(files)} docs, {len(over_rows)} at or over {limit} bytes"]
        for size, rel in rows if list_all else over_rows:
            lines.append(f"{'OVER ' if size >= limit else ''}{rel} bytes={size}")
        if not over_rows and not list_all:
            lines.append("no docs at or over the limit")
        return Found(
            lines=lines,
            status="INFO",
            fields={"files": len(files), "over": len(over_rows), "limit": limit},
        )
    judged = []
    for size, rel in rows:
        match = _doc_tier(tiers, rel)
        tier_name, budget = match if match is not None else ("default", limit)
        judged.append((size, rel, tier_name, budget))
    over_rows = [row for row in judged if row[0] >= row[3]]
    over_by_tier: dict[str, int] = {}
    for _size, _rel_path, tier_name, _budget in over_rows:
        over_by_tier[tier_name] = over_by_tier.get(tier_name, 0) + 1
    tier_desc = ", ".join(
        f"{name} {tier_limit}" for name, tier_limit, _patterns in tiers
    )
    lines = [
        f"docs-size: {len(files)} docs, {len(over_rows)} over budget "
        f"(tiers: {tier_desc}; default {limit})"
    ]
    shown = judged if list_all else over_rows
    for size, rel, tier_name, budget in shown:
        lines.append(
            f"{'OVER ' if size >= budget else ''}{rel} bytes={size} "
            f"(tier {tier_name}, budget {budget})"
        )
    if not over_rows and not list_all:
        lines.append("no docs over budget")
    fields = {
        "files": len(files),
        "over": len(over_rows),
        "limit": limit,
        "tiers": [name for name, _tier_limit, _patterns in tiers],
        "over_by_tier": over_by_tier,
    }
    over_map = {rel: size for size, rel, _tier_name, _budget in over_rows}
    if save_baseline:
        _write_size_baseline(root, save_baseline, over_map)
        lines.append(
            f"baseline: wrote {len(over_map)} standing over-budget "
            f"doc(s) to {save_baseline}"
        )
        return Found(
            lines=lines,
            status="PASS",
            fields={**fields, "baseline": save_baseline, "baselined": len(over_map)},
        )
    baseline_rel = DOCS_BASELINE if baseline is None else baseline
    recorded = None
    if baseline_rel:
        recorded, problem = _load_size_baseline(root, baseline_rel)
        if problem:
            return Found(
                lines=[
                    f"docs-size: the size baseline could not be used: {problem}",
                    "Fix the baseline file or remove it; the standing "
                    "debt was not judged against it.",
                ],
                status="FAIL",
                fields={"error": "size-baseline-unreadable", "files": len(files)},
            )
    if recorded is None:
        return Found(
            lines=lines,
            status="FAIL" if over_rows else "PASS",
            fields=fields,
        )
    standing, new, grown, stale = _baseline_split(over_map, recorded)
    lines += _baseline_lines(
        "docs-size", baseline_rel, recorded, standing, new, grown, stale, over_map
    )
    return Found(
        lines=lines,
        status="FAIL" if (new or grown or stale) else "PASS",
        fields=_baseline_fields(fields, baseline_rel, standing, new, grown, stale),
    )


# --------------------------------------------------------------------------
# docs-size --dupes — the repeated-sentence sweep (issue #282)
# --------------------------------------------------------------------------

# The demo's --dupes minimum: a normalized sentence shorter than
# this is a fragment or a connective phrase, not a rule standing
# in two homes.
DOC_DUPES_MIN_CHARS = 60

# The confession file, relative to the target root: a JSON list of
# {"sentence": ..., "why": ...} entries naming the repeated
# sentences that stand repeated on purpose.
DOC_DUPES_ALLOW = "design/doc-dupes-allow.json"

# The demo's sentence split: on sentence-ending punctuation
# (. ! ? : ;) followed by whitespace, and on newlines.
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?:;])\s+|\n+")
_NON_WORD = re.compile(r"[^a-z0-9]+")


def _normalize_sentence(text: str) -> str:
    """The demo's normalization: lowercase, every run of
    non-alphanumerics becomes one space, stripped. Markdown
    furniture, punctuation and case all wash out, so two copies
    of a rule match however each home dressed it."""
    return _NON_WORD.sub(" ", text.lower()).strip()


def _doc_sentences(text: str):
    """Yield (segment, 1-based line of its first character) over
    one doc's prose, split the demo's way.

    Fenced code blocks are not prose: fence lines toggle a
    blanking that preserves line numbers, so code standing in
    two docs is never a finding. Table rows are compared (the
    demo compared them; normalization strips the pipes anyway)."""
    lines = text.split("\n")
    in_fence = False
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            lines[i] = ""
        elif in_fence:
            lines[i] = ""
    prose = "\n".join(lines)
    start = 0
    line_no = 1
    for match in _SENTENCE_SPLIT.finditer(prose):
        yield prose[start : match.start()], line_no
        line_no += prose.count("\n", start, match.end())
        start = match.end()
    yield prose[start:], line_no


def _load_doc_dupes_allow(root: Path, allow_rel: str):
    """(entries, problem): entries maps a normalized sentence to
    its written why. The file is user-maintained, so it is
    validated at the load in plain words: unreadable JSON, a
    non-list top level, an entry with no "sentence", or an entry
    with no written "why" is a problem the sweep reports instead
    of sweeping — the do-not-merge discipline (a confession
    nobody can read the reason for is a confession nobody can
    judge)."""
    path = root / allow_rel
    if not path.is_file():
        return {}, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        return None, f"allow file {allow_rel} cannot be read as JSON: {e}"
    if not isinstance(data, list):
        return None, f"allow file {allow_rel} must hold a JSON list of allow entries"
    entries: dict[str, str] = {}
    for n, entry in enumerate(data, 1):
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("sentence"), str)
            or not entry["sentence"].strip()
        ):
            return None, f'allow file {allow_rel} entry {n} has no "sentence"'
        if not str(entry.get("why", "")).strip():
            return None, (
                f'allow file {allow_rel} entry {n} has no "why": a '
                "confession with no reason written is not a confession"
            )
        entries[_normalize_sentence(entry["sentence"])] = str(entry["why"]).strip()
    return entries, None


def doc_dupes(
    root: Path,
    *,
    min_chars: int = DOC_DUPES_MIN_CHARS,
    allow_rel: str = DOC_DUPES_ALLOW,
) -> Found:
    """Sentences standing in two or more of the tree's docs —
    the repeated-sentence half of the demo's doc signal-to-noise
    sweep (docs-size --dupes), over the same doc set docs_size
    walks. Each repeat is a candidate for one canonical home
    with pointers elsewhere: the docs-sweep job's standing rule
    ("every standing rule has exactly one canonical home, with
    pointers — never copies — everywhere else").

    Two copies are the same sentence under the demo's
    normalization at or over `min_chars` normalized characters.
    A repeat inside one doc is not a finding — a doc may restate
    its own summary; the drift hazard is a rule living in two
    homes. A repeat confessed in the allow file with a written
    why stands resolved (INFO, the why quoted); an unconfessed
    repeat FAILs, and so does an allow entry naming a sentence
    no longer repeated (stale — the file is the exact list of
    kept confessions) — the dupes gate's discipline at doc
    scale. A tree with no docs says so plainly (INFO), never a
    vacuous PASS over an empty doc set."""
    if min_chars < 1:
        return Found(
            lines=[
                f"--min-chars must be 1 or more, got {min_chars}: a "
                "minimum of zero or less names no length — every "
                "fragment would compare. Nothing was swept."
            ],
            status="FAIL",
            fields={"error": "bad-min-chars", "min_chars": min_chars},
        )
    if not root.is_dir():
        return _missing_root(root, "docs to sweep for repeated sentences")
    files = _doc_files(root)
    if not files:
        return Found(
            lines=[
                f"No Markdown docs under {root} (root, design/, docs/, .grok/skills/).",
                "The repeated-sentence sweep examines a documented "
                "tree; this one has no docs to sweep.",
            ],
            fields={"files": 0, "repeated": 0},
        )
    allow, problem = _load_doc_dupes_allow(root, allow_rel)
    if problem is not None:
        return Found(
            lines=[problem + " Nothing was swept."],
            status="FAIL",
            fields={"error": "allow-file", "allow": allow_rel},
        )
    seen: dict[str, dict[str, int]] = {}
    for path in files:
        rel = _rel(root, path)
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            return Found(
                lines=[
                    f"{rel} cannot be read: {e}. The sweep covers "
                    "the whole doc set or says why not — nothing "
                    "was swept."
                ],
                status="FAIL",
                fields={"error": "unreadable-doc", "file": rel},
            )
        per_doc: dict[str, int] = {}
        for segment, line_no in _doc_sentences(text):
            sentence = _normalize_sentence(segment)
            if len(sentence) >= min_chars and sentence not in per_doc:
                per_doc[sentence] = line_no
        for sentence, line_no in per_doc.items():
            seen.setdefault(sentence, {})[rel] = line_no
    hits = {s: homes for s, homes in seen.items() if len(homes) > 1}
    unconfessed = {s: h for s, h in hits.items() if s not in allow}
    confessed = {s: h for s, h in hits.items() if s in allow}
    stale = sorted(s for s in allow if s not in hits)
    lines = [
        f"doc-dupes: {len(files)} docs, {len(seen)} sentences of "
        f"{min_chars}+ chars, {len(hits)} repeated across docs "
        f"({len(unconfessed)} unconfessed, {len(confessed)} "
        f"confessed, {len(stale)} stale allow entries)"
    ]
    for sentence in sorted(unconfessed, key=lambda s: (-len(s), s)):
        homes = ", ".join(
            f"{rel}:{line}" for rel, line in sorted(unconfessed[sentence].items())
        )
        lines.append(f"  [{len(sentence)}] {homes} :: {sentence[:90]}")
    for sentence in sorted(confessed, key=lambda s: (-len(s), s)):
        homes = ", ".join(
            f"{rel}:{line}" for rel, line in sorted(confessed[sentence].items())
        )
        lines.append(
            f"  confessed [{len(sentence)}] {homes} :: "
            f"{sentence[:90]} — why: {allow[sentence]}"
        )
    for sentence in stale:
        lines.append(
            f"  stale allow entry :: {sentence[:90]} — no longer "
            "repeated; the allow file is the exact list of kept "
            "confessions, so retire the entry or restore the copy"
        )
    if not hits and not stale:
        lines.append(
            f"no sentence of {min_chars}+ chars stands in more than one doc"
        )
    status = (
        "FAIL"
        if (unconfessed or stale)
        else ("INFO" if confessed else "PASS")
    )
    return Found(
        lines=lines,
        status=status,
        fields={
            "files": len(files),
            "sentences": len(seen),
            "repeated": len(hits),
            "unconfessed": len(unconfessed),
            "confessed": len(confessed),
            "stale": len(stale),
            "min_chars": min_chars,
        },
    )


# --------------------------------------------------------------------------
# file-cap — per-type size cap and duplicate basenames (issue #101)
# --------------------------------------------------------------------------


def _typed_files(root: Path, roots: list[str], exts: tuple[str, ...]) -> list[Path]:
    """Files of one type under the tree's code roots, sorted."""
    out: list[Path] = []
    for rel_root in roots:
        base = root / rel_root
        if not base.is_dir():
            continue
        for dirpath, filenames in _walk(base):
            for name in filenames:
                if name.lower().endswith(exts):
                    out.append(dirpath / name)
    return sorted(out)


def file_cap(
    root: Path,
    *,
    type_name: str | None = None,
    limit: int | None = None,
    baseline: str | None = None,
    save_baseline: str | None = None,
) -> Found:
    """Size cap and duplicate basenames, per configured file type.

    The generic surface the Godot script-cap never tried to be
    (issue #101): the tree declares its file types — name,
    extensions, an independent byte limit per type — as a
    ``file_types`` section in design/routes.yaml, and this check
    caps every file of each type under the tree's code roots and
    fails on duplicate basenames within a type. Undeclared, the
    types are the defaults (python + gdscript at 10,000 bytes).
    The Godot stray-file rule does not carry over: the universe
    is the code roots, full stop — where a project's code lives
    is its own layout, not a Godot assumption.

    The dupe rule counts in the type's declared scope (issue
    #165): ``roots`` across the whole code-root set, ``package``
    within one directory only, ``off`` not at all, with
    ``dupe_allow`` naming basenames the rule allows anyway.
    Undeclared, the scope follows the type's extensions —
    gdscript ``roots`` (class_name registration is project-wide),
    python ``package`` (modules resolve by dotted path, so a
    basename in another package is a different module, and an
    ``__init__.py`` — one per directory by construction — is
    never a dupe). A Godot tree's verdicts are unchanged unless
    its declaration opts into another scope.

    Under the cap sits the sweep band (issue #278, the demo's
    second tier): a file at or over its type's band floor and
    under the cap is reported as a BAND row — working pressure
    for a size sweep, never a failure, so the verdict, the OVER
    and DUPE rows, and the exit code stand exactly as they did
    without the band. The band floor is the type's declared
    ``band`` or, undeclared, half its limit (the demo's 5,000
    under a 10,000 floor); a ``limit`` override moves a derived
    band with it. Consumers read the band from these rows —
    bot-status's size-sweep headline is one — rather than
    re-walking the tree to recompute it.

    ``limit`` overrides the cap of the single type named by
    ``type_name``; without a type it has no honest meaning (each
    type carries its own limit), so it is refused in plain words.
    A run whose selected types hold no files at all examined
    nothing, and says so as an INFO — never a vacuous PASS
    (issue #64's rule).

    The verdict ratchets against a size baseline (issue #283;
    see the baseline section above): `baseline` names the
    file — None reads the conventional
    design/file-cap-baseline.json when it stands, "" disables
    the ratchet — and `save_baseline` writes the current
    over-cap map to the named file instead of judging against
    one. The baseline covers the size debt only: duplicate
    basenames fail as they always have. A sliced run (a
    ``type_name`` or ``limit`` override) never consults or
    writes one — the baseline records the whole standing debt
    under the declared caps, not a slice of it — and says so
    when a baseline file stands."""
    if limit is not None and limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "cap puts every file over it. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    if limit is not None and not type_name:
        return Found(
            lines=[
                "--limit overrides one type's cap, but no --type "
                "names which: each configured type carries its own "
                "limit, so a bare override has nothing honest to "
                "apply to. Name the type, e.g. "
                "--type python --limit 12000. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "limit-without-type", "limit": limit},
        )
    if not root.is_dir():
        return _missing_root(root, "files to cap-check")
    types, problem = file_types(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the file types file-cap "
                f"checks, but they could not be read: {problem}",
                "Fix the declaration (a top-level file_types mapping "
                "of type name to extensions, limit and dupe scope) "
                "or remove it to use the default types (python .py, "
                f"gdscript .gd; {FILE_CAP_BYTES} bytes each). "
                "Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "file-types-unreadable", "checked": 0},
        )
    roots, problem = code_roots(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the code roots file-cap "
                f"checks under, but they could not be read: {problem}",
                "Fix the declaration (a top-level code_roots list of "
                "tree-relative directories) or remove it to use the "
                "default roots (scripts/, tools/data/). Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "code-roots-unreadable", "checked": 0},
        )
    if type_name:
        selected = [entry for entry in types if entry.name == type_name]
        if not selected:
            known = ", ".join(entry.name for entry in types)
            return Found(
                lines=[
                    f"--type {type_name} names no configured file "
                    f"type: this tree configures {known}. Nothing "
                    "was checked."
                ],
                status="FAIL",
                fields={"error": "unknown-type", "type": type_name},
            )
        types = selected
    if limit is not None:
        types = [entry._replace(limit=limit) for entry in types]

    lines: list[str] = []
    over_rows: list[tuple[int, str, str, int]] = []
    band_rows: list[tuple[int, str, str, int]] = []
    dupe_rows: list[tuple[str, str, list[str]]] = []
    checked = 0
    for entry in types:
        files = _typed_files(root, roots, entry.extensions)
        checked += len(files)
        lines.append(
            f"{entry.name} ({', '.join(entry.extensions)}): "
            f"{len(files)} file(s), cap {entry.limit} bytes, "
            f"dupes {entry.dupes}"
        )
        floor = band_floor(entry)
        by_key: dict[tuple[str, str], list[str]] = {}
        for path in files:
            size = path.stat().st_size
            if size >= entry.limit:
                over_rows.append((size, _rel(root, path), entry.name, entry.limit))
            elif size >= floor:
                band_rows.append((size, _rel(root, path), entry.name, entry.limit))
            if entry.dupes == "off":
                continue
            base = path.name.lower()
            if base in entry.dupe_allow:
                continue
            # "roots" keys on the basename alone; "package" keys
            # on the directory too, so a basename only counts
            # against files beside it.
            key = (str(path.parent), base) if entry.dupes == "package" else ("", base)
            by_key.setdefault(key, []).append(_rel(root, path))
        for (_where, base), paths in sorted(by_key.items()):
            if len(paths) > 1:
                dupe_rows.append((base, entry.name, paths))
    if not checked:
        wanted = ", ".join(
            f"{entry.name} ({', '.join(entry.extensions)})" for entry in types
        )
        return Found(
            lines=[
                f"No files of the configured types ({wanted}) under "
                f"the code roots ({', '.join(roots)}) in {root}.",
                "File-cap examined nothing, so this is not a PASS: "
                "point the tree's code_roots at its code, or declare "
                "its file types in design/routes.yaml.",
            ],
            fields={"checked": 0, "roots": ",".join(roots)},
        )
    over_rows.sort(key=lambda row: (-row[0], row[1]))
    band_rows.sort(key=lambda row: (-row[0], row[1]))
    lines += [
        f"OVER\t{size}\t{rel} ({name}, cap {cap} bytes)"
        for size, rel, name, cap in over_rows
    ]
    lines += [
        f"BAND\t{size}\t{rel} ({name}, cap {cap} bytes)"
        for size, rel, name, cap in band_rows
    ]
    lines += [
        f"DUPE\t{base}\t" + " | ".join(paths) + f" ({name})"
        for base, name, paths in dupe_rows
    ]
    header = (
        f"file-cap: {checked} file(s) of {len(types)} type(s) "
        f"under {', '.join(roots)}"
    )
    if not (over_rows or dupe_rows):
        lines.append("no oversize files, no duplicate basenames")
    fields = {
        "checked": checked,
        "types": len(types),
        "over": len(over_rows),
        "band": len(band_rows),
        "dupes": len(dupe_rows),
        "roots": ",".join(roots),
    }
    over_map = {rel: size for size, rel, _name, _cap in over_rows}
    sliced = type_name is not None or limit is not None
    if save_baseline:
        _write_size_baseline(root, save_baseline, over_map)
        lines.append(
            f"baseline: wrote {len(over_map)} standing over-cap "
            f"file(s) to {save_baseline}"
        )
        if dupe_rows:
            lines.append(
                "The baseline covers the size debt only; the duplicate "
                "basenames above are not baselined and still fail."
            )
        return Found(
            lines=[header] + lines,
            status="FAIL" if dupe_rows else "PASS",
            fields={**fields, "baseline": save_baseline, "baselined": len(over_map)},
        )
    baseline_rel = FILE_CAP_BASELINE if baseline is None else baseline
    recorded = None
    if baseline_rel and not sliced:
        recorded, problem = _load_size_baseline(root, baseline_rel)
        if problem:
            return Found(
                lines=[
                    f"file-cap: the size baseline could not be used: {problem}",
                    "Fix the baseline file or remove it; the standing "
                    "debt was not judged against it.",
                ],
                status="FAIL",
                fields={"error": "size-baseline-unreadable", "checked": checked},
            )
    if sliced and baseline_rel and (root / baseline_rel).is_file():
        lines.append(
            f"baseline: {baseline_rel} stands but was not consulted — "
            "a --type/--limit run judges a slice, and the baseline "
            "records the whole standing debt"
        )
    if recorded is None:
        problems = len(over_rows) + len(dupe_rows)
        return Found(
            lines=[header] + lines,
            status="FAIL" if problems else "PASS",
            fields=fields,
        )
    standing, new, grown, stale = _baseline_split(over_map, recorded)
    lines += _baseline_lines(
        "file-cap", baseline_rel, recorded, standing, new, grown, stale, over_map
    )
    problems = len(new) + len(grown) + len(stale) + len(dupe_rows)
    return Found(
        lines=[header] + lines,
        status="FAIL" if problems else "PASS",
        fields=_baseline_fields(fields, baseline_rel, standing, new, grown, stale),
    )


# --------------------------------------------------------------------------
# load-graph — routes.yaml vs the design docs it routes
# --------------------------------------------------------------------------

# The doc paths a routes file can name: the design docs it routes,
# a tree's docs/ folder, and — since the two-folder split (issue
# #95) — protocol/ docs. Routes name protocol docs in their boot,
# requires, gates and indexes sections (the starter's skeleton in
# issue #139 does exactly that), and a named file is existence-
# checked whatever folder it lives in. Protocol docs are NOT
# required to be routed: the protocol index is their front door
# (docs/doc.md), so the "doc not routed" failure below stays a
# design-only rule.
_ROUTE_REF_RE = re.compile(r"(?:design|docs|protocol)/[\w./-]+\.md")


# --------------------------------------------------------------------------
# load-graph — the status vocabularies (issue #178)
# --------------------------------------------------------------------------
#
# docs/doc.md (issue #155) closes two vocabularies per tree, each
# declared in a folder index's status key and nowhere else: a
# design doc's *kind*, carried in its Status: header, and the
# *lifecycle* words, carried in the indexes' Status columns and
# repeated in a protocol doc's Status line. The axes stay
# separate: a header is judged against the kinds, a Status column
# or protocol Status line against the lifecycle, never the other
# axis's words. The starter's templates (issue #139) write the
# declarations in one shape — a "## Status key" section whose
# Kinds / Lifecycle paragraphs list the words as backticked spans
# with parenthesised glosses — and this section reads exactly
# that shape. A tree whose indexes declare no vocabulary for an
# axis is not judged on that axis: the check says so in a note
# line rather than inventing a default (the demo's eleven
# drifted Status strings, audit issue #141, are what an
# undeclared, unchecked vocabulary becomes).

_HEADING_RE = re.compile(r"^#{1,6}\s")
_BACKTICK_RE = re.compile(r"`([^`]+)`")
_PARENS_RE = re.compile(r"\([^()]*\)")


def _status_key_span(text: str) -> tuple[int, int] | None:
    """(start, end) line indexes of an index's ## Status key
    section — the heading line at start, running to the next
    heading of the same or higher level — or None when the index
    carries no status key. The one locator both status-key
    readers share (issue #322): a heading is read with its
    leading whitespace stripped, and the first heading whose text
    names the status key, in any case, opens the section, so the
    vocabulary check above and the truthfulness check below can
    never read different sections of the same index."""
    lines = text.splitlines()
    start = None
    level = 0
    for i, line in enumerate(lines):
        stripped = line.strip()
        match = _HEADING_RE.match(stripped)
        if match and "status key" in line.lower():
            start = i
            level = len(stripped) - len(stripped.lstrip("#"))
            break
    if start is None:
        return None
    end = len(lines)
    for i in range(start + 1, len(lines)):
        stripped = lines[i].strip()
        match = _HEADING_RE.match(stripped)
        if match and len(stripped) - len(stripped.lstrip("#")) <= level:
            end = i
            break
    return start, end


def _status_key_paragraphs(text: str) -> list[str]:
    """The paragraphs of an index's ## Status key section, wrapped
    lines joined; [] when the index carries no status key. A
    heading of any level ends the paragraph run: a heading line
    is never paragraph content."""
    span = _status_key_span(text)
    if span is None:
        return []
    start, end = span
    lines = text.splitlines()
    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines[start + 1 : end]:
        if _HEADING_RE.match(line.strip()):
            break
        if line.strip():
            current.append(line.strip())
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return paragraphs


def _declared_words(paragraph: str) -> list[str]:
    """The backticked words a status-key paragraph declares, its
    parenthesised glosses removed first (a gloss may itself quote
    a word — the `Status:` in the Kinds lead-in is not a kind).
    The words are the list the paragraph declares: spans joined
    by list punctuation alone. The first span whose lead-in is
    prose ends the list — the protocol key's closing sentence
    names `design/README.md` as the other declaring index, and
    that cross-reference is not a fourth lifecycle word."""
    text = _PARENS_RE.sub(" ", paragraph)
    words: list[str] = []
    end = 0
    for match in _BACKTICK_RE.finditer(text):
        if words:
            separator = text[end:match.start()].strip(" ,;:")
            separator = re.sub(r"^(and|or)\b", "", separator).strip(" ,;:")
            if separator:
                break
        word = match.group(1).strip()
        if word and word not in words:
            words.append(word)
        end = match.end()
    return words


def _index_vocabulary(index_path: Path) -> tuple[list[str], list[str]]:
    """(kinds, lifecycle) declared by one folder index's status
    key; either list is empty when the index declares nothing for
    that axis. The protocol key names its lifecycle in the
    paragraph about the docs' Status lines rather than under a
    Lifecycle lead word, so that paragraph is its declaration."""
    if not index_path.is_file():
        return [], []
    text = index_path.read_text(encoding="utf-8-sig", errors="replace")
    kinds: list[str] = []
    lifecycle: list[str] = []
    for paragraph in _status_key_paragraphs(text):
        lead = paragraph.lstrip("*_ ").casefold()
        if lead.startswith("kinds"):
            kinds = _declared_words(paragraph) or kinds
        elif lead.startswith("lifecycle") or (
            "status line" in lead and "lifecycle" in lead
        ):
            lifecycle = _declared_words(paragraph) or lifecycle
    return kinds, lifecycle


def _status_header(text: str) -> str | None:
    """A doc's Status: header value, read the way the starter
    reads it: the first Status: line in the head of the doc,
    before the first section heading. The value is the word(s)
    before the " — " the protocol shape hangs its decided-by
    tail on, with any emphasis wrapping removed; None when the
    doc carries no Status line."""
    for line in text.splitlines()[:15]:
        if line.startswith("Status:"):
            value = line.split(":", 1)[1].split(" — ")[0]
            return value.strip().strip("*_`").strip()
        if line.startswith("## "):
            break
    return None


def _status_table_rows(
    text: str,
) -> Iterator[tuple[list[str], list[str] | None, int] | None]:
    """The one scan of an index's tables both Status readers
    share (issue #322). Each event is (header cells, row cells,
    Status column): a header row — one whose cells name a Status
    column — yields its cells with row cells None, a body row
    yields under the header in force, and a non-table line
    closes the table in force with a None event, so a reader
    tracking its own governing header sees the block boundary.
    The |---|---| separator row is skipped."""
    header: list[str] | None = None
    status_col: int | None = None
    in_table = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            if in_table:
                yield None
                in_table = False
            header = None
            status_col = None
            continue
        in_table = True
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and all(cell and set(cell) <= set("-: ") for cell in cells):
            continue  # the |---|---| separator row
        found = [i for i, cell in enumerate(cells) if cell.casefold() == "status"]
        if found:
            header = cells
            status_col = found[0]
            yield header, None, status_col
            continue
        if header is not None and status_col is not None and len(cells) > status_col:
            yield header, cells, status_col


def _index_status_rows(text: str) -> list[tuple[str, str]]:
    """(doc, status) pairs from an index's tables that carry a
    Status column: every body row's Status cell, verbatim."""
    rows: list[tuple[str, str]] = []
    for event in _status_table_rows(text):
        if event is None:
            continue
        _header, cells, status_col = event
        if cells is not None:
            rows.append((cells[0], cells[status_col].strip("` ")))
    return rows


def _status_vocabulary_problems(
    root: Path, docs: list[str], referenced: set[str]
) -> tuple[list[str], list[str]]:
    """(problems, notes): the routed docs' Status headers and the
    indexes' Status columns against the vocabularies the indexes
    declare (issue #178). An axis with surfaces but no declaration
    earns a note, not a judgement. The protocol index itself is
    not Status-line-checked: it is the declaring document, and
    its own standing is its table."""
    problems: list[str] = []
    notes: list[str] = []
    kinds, design_lifecycle = _index_vocabulary(root / "design" / "README.md")
    _, protocol_lifecycle = _index_vocabulary(root / "protocol" / "README.md")

    def read(rel: str) -> str:
        return (root / rel).read_text(encoding="utf-8-sig", errors="replace")

    if kinds:
        for rel in docs:
            value = _status_header(read(rel))
            if value is None:
                problems.append(
                    f"{rel}: no Status header — design/README.md declares "
                    f"the kind vocabulary ({', '.join(kinds)}), and a "
                    "routed design doc names its kind in its Status header"
                )
            elif value not in kinds:
                problems.append(
                    f"{rel}: Status header names kind '{value}', which "
                    "design/README.md does not declare (declared kinds: "
                    f"{', '.join(kinds)})"
                )
    elif docs:
        notes.append(
            "load-graph: design/README.md declares no kind vocabulary "
            "in a status key — the design docs' Status headers are "
            "not judged"
        )

    for index_rel, lifecycle in (
        ("design/README.md", design_lifecycle),
        ("protocol/README.md", protocol_lifecycle),
    ):
        if not (root / index_rel).is_file():
            continue
        rows = _index_status_rows(read(index_rel))
        if lifecycle:
            for doc, value in rows:
                if not value:
                    problems.append(
                        f"{index_rel}: the row for {doc} names no lifecycle "
                        "status (declared lifecycle: "
                        f"{', '.join(lifecycle)})"
                    )
                elif value not in lifecycle:
                    problems.append(
                        f"{index_rel}: the row for {doc} carries lifecycle "
                        f"status '{value}', which the index's status key "
                        "does not declare (declared lifecycle: "
                        f"{', '.join(lifecycle)})"
                    )
        elif rows:
            notes.append(
                f"load-graph: {index_rel} declares no lifecycle vocabulary "
                "in a status key — its Status column is not judged"
            )

    routed_protocol = sorted(
        rel
        for rel in referenced
        if rel.startswith("protocol/")
        and rel != "protocol/README.md"
        and (root / rel).is_file()
    )
    if protocol_lifecycle:
        for rel in routed_protocol:
            value = _status_header(read(rel))
            if value is None:
                problems.append(
                    f"{rel}: no Status line — protocol/README.md declares "
                    f"the lifecycle vocabulary "
                    f"({', '.join(protocol_lifecycle)}), and a routed "
                    "protocol doc repeats its lifecycle in its Status line"
                )
            elif value not in protocol_lifecycle:
                problems.append(
                    f"{rel}: Status line names lifecycle '{value}', which "
                    "protocol/README.md does not declare (declared "
                    f"lifecycle: {', '.join(protocol_lifecycle)})"
                )
    elif routed_protocol:
        notes.append(
            "load-graph: protocol/README.md declares no lifecycle "
            "vocabulary in a status key — the routed protocol docs' "
            "Status lines are not judged"
        )
    return problems, notes
# load-graph buckets — conflicts_with / boot_max / fetch_ban /
# boot_budgets (issue #187)
# --------------------------------------------------------------------------

# The starter's routes skeleton declares three buckets —
# conflicts_with, boot_max, fetch_ban — that the demo's load-graph
# checker enforced and GameRight's, until now, did not: the
# declarations were inert schema. This section restores the demo's
# enforcement parity in GameRight's shapes (semantics transferred,
# no demo code copied — the demo is a Godot/game tree married to
# its own boot stack):
#
# - conflicts_with: an unknown source or target FAILs, and two
#   routed things declared conflicting whose trigger phrases share
#   a content token FAIL — the pair is declared un-readable-
#   together precisely because their triggers overlap.
# - boot_max: structural FAILs (a boot_max key that names no boot
#   path, a boot path with no entry, a listed doc missing from
#   the tree, an entry missing the boot doc itself or the agents
#   file), byte budgets when the tree declares boot_budgets, and
#   boot-instruct containment: a boot doc may not send its reader
#   to a doc outside its declared boot set.
# - fetch_ban: a banned phrase found in its named doc FAILs,
#   naming the phrase and the doc.
#
# Adaptations from the demo, named: the demo read trigger phrases
# for jobs from a separate job_read_when map; GameRight routes
# carry phrases only on doors (read_when) and gates (when), so a
# job's trigger tokens are its owning door's, and a doc-path ref
# takes the tokens of the doors and gates that route it. The
# demo's required boot_max entries were its own three hard-coded
# boot paths with their shared requires; GameRight requires only
# what every tree has — the boot doc itself and the agents file —
# and leaves the rest of the set to the tree. The demo's budgets
# lived in a bot-only JSON file read only in bot mode; GameRight
# declares them in routes.yaml (the boot_budgets section, see
# gameright.core.found.boot_budgets) and enforces them on every
# run. An undeclared bucket — absent or an empty {} — judges
# nothing: the buckets are à la carte like every routes section.

# The trigger-phrase stop words: function words and routing
# boilerplate that carry no topic, so two phrases sharing only
# these do not share a trigger. (The demo's read_when stop set,
# carried over as semantics.)
_TRIGGER_STOP = frozenset(
    {
        "a", "an", "and", "as", "at", "changing", "deciding", "for",
        "from", "in", "into", "is", "not", "of", "on", "or", "the",
        "to", "touching", "vs", "when", "whether", "with", "writing",
        "something", "asked", "user", "named", "live", "rules",
        "notes", "text", "copy", "feature", "system", "internals",
        "chrome", "layout", "flow", "check", "gap", "missing", "bar",
        "scale",
    }
)

_TRIGGER_TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)

# A line that forbids a read is not an instruction to read: the
# demo's boot-instruct scan skipped negated lines, and so does
# the containment check below.
_NEGATE_LINE_RE = re.compile(
    r"(?i)^\s*(?:-\s*)?(?:\*\*)?(?:do not|don't|never|must not)\b"
)

# The doc paths a boot doc can cite: the routed folders, in the
# same shape _ROUTE_REF_RE existence-checks in the routes text.
_CITE_RE = re.compile(r"(?:design|docs|protocol)/[\w./-]+\.md")


def _stem_token(token: str) -> str:
    """A trigger token's stem: light plural folding, so 'strikes'
    and 'strike' are the same trigger (the demo's stemming)."""
    word = token.lower()
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("sses"):
        return word[:-2]
    if word.endswith("es") and len(word) > 4:
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def _phrase_tokens(phrase: str) -> set[str]:
    """The content tokens of a trigger phrase: stemmed, stop
    words and short tokens dropped."""
    tokens: set[str] = set()
    for raw in _TRIGGER_TOKEN_RE.findall(phrase or ""):
        token = _stem_token(raw)
        if token in _TRIGGER_STOP or len(token) < 3:
            continue
        tokens.add(token)
    return tokens


def _routed_paths(data: dict) -> set[str]:
    """Every doc path the routes name anywhere in their sections."""
    found: set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, str):
            if node.endswith(".md"):
                found.add(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data)
    return found


def _named_docs(section: object) -> dict[str, str]:
    """A name -> doc section (indexes, recipes, worker_jobs,
    skills): values are doc paths, or maps carrying a file."""
    out: dict[str, str] = {}
    if isinstance(section, dict):
        for name, value in section.items():
            if isinstance(value, str) and value.endswith(".md"):
                out[str(name)] = value
            elif isinstance(value, dict) and isinstance(value.get("file"), str):
                out[str(name)] = value["file"]
    return out


def _resolve_route_ref(data: dict, ref: str) -> tuple[str, set[str]] | None:
    """(doc, trigger tokens) for a name a bucket can cite, or None.

    A ref names a door, a job, a gate, a boot path, an entry of
    the named-doc sections (indexes / recipes / worker_jobs /
    skills), or a routed doc by its path — the demo's ref
    resolution, over GameRight's sections. Trigger tokens come
    from the phrases the routes carry: a door's read_when, a
    gate's when, a job's owning door's read_when, and for a doc
    named by path, the doors and gates that route it.
    """
    doors = data.get("doors") if isinstance(data.get("doors"), dict) else {}
    if ref in doors and isinstance(doors[ref], dict):
        spec = doors[ref]
        return str(spec.get("file") or ""), _phrase_tokens(str(spec.get("read_when") or ""))
    job_doc = ""
    job_tokens: set[str] = set()
    for spec in doors.values():
        if not isinstance(spec, dict):
            continue
        jobs, _problem = routes_jobs(spec)
        if ref in jobs:
            job_doc = str(jobs[ref])
            job_tokens |= _phrase_tokens(str(spec.get("read_when") or ""))
    if job_doc:
        return job_doc, job_tokens
    gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}
    if ref in gates and isinstance(gates[ref], dict):
        spec = gates[ref]
        return str(spec.get("file") or ""), _phrase_tokens(
            str(spec.get("when") or "").replace("_", " ")
        )
    boot = data.get("boot") if isinstance(data.get("boot"), dict) else {}
    boot_paths = boot.get("paths") if isinstance(boot.get("paths"), dict) else {}
    if ref in boot_paths:
        return str(boot_paths[ref]), set()
    for key in ("indexes", "recipes", "worker_jobs", "skills"):
        named = _named_docs(data.get(key))
        if ref in named:
            return named[ref], set()
    if ref.endswith(".md") and ref in _routed_paths(data):
        tokens: set[str] = set()
        for spec in doors.values():
            if not isinstance(spec, dict):
                continue
            jobs, _problem = routes_jobs(spec)
            if spec.get("file") == ref or ref in {str(target) for target in jobs.values()}:
                tokens |= _phrase_tokens(str(spec.get("read_when") or ""))
        for spec in gates.values():
            if isinstance(spec, dict) and spec.get("file") == ref:
                tokens |= _phrase_tokens(str(spec.get("when") or "").replace("_", " "))
        return ref, tokens
    return None


def _conflict_bucket_fails(data: dict, entries: dict[str, list[str]]) -> list[str]:
    fails: list[str] = []
    resolved: dict[str, tuple[str, set[str]] | None] = {}

    def resolve(ref: str) -> tuple[str, set[str]] | None:
        if ref not in resolved:
            resolved[ref] = _resolve_route_ref(data, ref)
        return resolved[ref]

    for src, targets in sorted(entries.items()):
        src_ref = resolve(src)
        if src_ref is None:
            fails.append(
                f"conflicts_with: {src} is not a door, job, gate or "
                "routed doc in design/routes.yaml"
            )
            continue
        for dest in targets:
            dest_ref = resolve(dest)
            if dest_ref is None:
                fails.append(
                    f"conflicts_with: {src} -> {dest}: {dest} is not a "
                    "door, job, gate or routed doc in design/routes.yaml"
                )
                continue
            shared = sorted(src_ref[1] & dest_ref[1])
            if shared:
                fails.append(
                    f"conflicts_with: {src} and {dest} are declared "
                    "conflicting but share read_when tokens: "
                    + ", ".join(shared)
                )
    return fails


def _boot_citations(text: str, agents: str) -> list[str]:
    """The docs a boot doc instructs its reader to open: folder
    paths and the agents file, on lines that do not forbid the
    read."""
    found: list[str] = []
    for line in text.splitlines():
        if _NEGATE_LINE_RE.search(line):
            continue
        found.extend(_CITE_RE.findall(line))
        if agents and agents in line:
            found.append(agents)
    return found


def _missing_doc_fail(path: str) -> bool:
    """Whether a missing-doc fail for this path is the bucket's to
    report: the generic referenced-doc check above already reports
    every design/docs/protocol path named in the routes text, so
    the buckets report only the paths that check cannot see
    (root docs and other non-routed shapes)."""
    return _ROUTE_REF_RE.fullmatch(path) is None


def _boot_bucket_fails(
    root: Path,
    data: dict,
    entries: dict[str, list[str]] | None,
    budgets,
) -> list[str]:
    fails: list[str] = []
    boot = data.get("boot") if isinstance(data.get("boot"), dict) else {}
    boot_paths = boot.get("paths") if isinstance(boot.get("paths"), dict) else {}
    agents = boot.get("agents") if isinstance(boot.get("agents"), str) else ""

    boot_files: list[str] = []
    if entries is not None:
        for name in sorted(entries):
            if name not in boot_paths:
                known = ", ".join(sorted(boot_paths)) or "none declared"
                fails.append(
                    f"boot_max: {name} is not a boot path in "
                    f"design/routes.yaml (boot paths: {known})"
                )
        for name in sorted(boot_paths):
            if name not in entries:
                fails.append(f"boot_max: boot path {name} has no boot_max entry")
        # The citations a boot doc may always make: the sections
        # that stand outside any one boot read (the demo's allowed
        # set — recipes, gates, indexes, skills, the bot-job docs;
        # here worker_jobs is the bot-job analog and exempt is the
        # notes-exempt analog).
        allowed_extra: set[str] = set()
        for key in ("recipes", "indexes", "worker_jobs", "skills"):
            allowed_extra |= set(_named_docs(data.get(key)).values())
        gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}
        for spec in gates.values():
            if isinstance(spec, dict) and isinstance(spec.get("file"), str):
                allowed_extra.add(spec["file"])
        exempt = data.get("exempt") if isinstance(data.get("exempt"), list) else []

        def exempted(cite: str) -> bool:
            return any(
                cite == str(entry) or (str(entry).endswith("/") and cite.startswith(str(entry)))
                for entry in exempt
            )

        for name, listed in sorted(entries.items()):
            if name not in boot_paths:
                continue
            own = str(boot_paths[name])
            for required, what in ((own, "the boot doc itself"), (agents, "the agents file")):
                if required and required not in listed:
                    fails.append(
                        f"boot_max: {name} must list {what} ({required})"
                    )
            for posix in listed:
                if posix not in boot_files:
                    boot_files.append(posix)
                if not (root / posix).is_file() and _missing_doc_fail(posix):
                    fails.append(
                        f"boot_max: {name} lists a doc that is not in "
                        f"the tree: {posix}"
                    )
            boot_doc = root / own
            if boot_doc.is_file():
                text = boot_doc.read_text(encoding="utf-8-sig", errors="replace")
                allowed = set(listed) | allowed_extra | {own}
                extra = sorted(
                    {
                        cite
                        for cite in _boot_citations(text, agents)
                        if cite != own and cite not in allowed and not exempted(cite)
                    }
                )
                if extra:
                    fails.append(
                        f"boot_max: {own} (boot path {name}) sends its "
                        "reader outside its boot_max set: " + ", ".join(extra)
                    )
    if budgets is not None:
        unbudgeted = set(budgets.unbudgeted)
        for posix, cap in sorted(budgets.files.items()):
            if posix in unbudgeted:
                continue
            path = root / posix
            if not path.is_file():
                if _missing_doc_fail(posix):
                    fails.append(
                        f"boot_budgets: the budget names a doc that is "
                        f"not in the tree: {posix}"
                    )
                continue
            size = path.stat().st_size
            if size > cap:
                fails.append(
                    f"boot file over its byte budget: {posix} is {size} "
                    f"bytes, budget {cap} (design/routes.yaml boot_budgets)"
                )
        if entries is not None:
            for posix in boot_files:
                if posix in unbudgeted or posix in budgets.files:
                    continue
                fails.append(
                    f"boot_budgets: no byte budget declared for boot "
                    f"file {posix}, and it is not in boot_budgets' "
                    "unbudgeted list"
                )
        for name, (cap, members) in sorted(budgets.sets.items()):
            total = 0
            for posix in members:
                path = root / posix
                if not path.is_file():
                    if _missing_doc_fail(posix):
                        fails.append(
                            f"boot_budgets: set {name} names a doc that "
                            f"is not in the tree: {posix}"
                        )
                    continue
                total += path.stat().st_size
            if total > cap:
                fails.append(
                    f"boot read set over its byte budget: {name} totals "
                    f"{total} bytes, budget {cap} "
                    "(design/routes.yaml boot_budgets)"
                )
    return fails


def _fetch_bucket_fails(root: Path, entries: dict[str, list[str]]) -> list[str]:
    fails: list[str] = []
    for posix, phrases in sorted(entries.items()):
        path = root / posix
        if not path.is_file():
            if _missing_doc_fail(posix):
                fails.append(f"fetch_ban: {posix} is not in the tree")
            continue
        lowered = path.read_text(encoding="utf-8-sig", errors="replace").lower()
        for phrase in dict.fromkeys(phrases):
            if phrase.lower() in lowered:
                fails.append(
                    f"fetch_ban: {posix} contains the banned phrase "
                    f"{phrase!r}"
                )
    return fails


def _bucket_fails(root: Path, data: dict) -> tuple[list[str], int]:
    """(fails, declared bucket count) for the routes buckets.

    Each accessor reports a broken declaration as a problem; a
    problem is a fail here — the declaration is the input the
    verdict stands on, so it is never silently defaulted past.
    """
    fails: list[str] = []
    declared = 0
    conflicts, problem = conflicts_with(root)
    if problem:
        fails.append(problem)
    elif conflicts is not None:
        declared += 1
        fails.extend(_conflict_bucket_fails(data, conflicts))
    boot_entries, problem = boot_max(root)
    if problem:
        fails.append(problem)
    budgets, problem = boot_budgets(root)
    if problem:
        fails.append(problem)
    if boot_entries is not None:
        declared += 1
    if budgets is not None:
        declared += 1
    if boot_entries is not None or budgets is not None:
        fails.extend(_boot_bucket_fails(root, data, boot_entries, budgets))
    bans, problem = fetch_ban(root)
    if problem:
        fails.append(problem)
    elif bans is not None:
        declared += 1
        fails.extend(_fetch_bucket_fails(root, bans))
    return fails, declared


# --------------------------------------------------------------------------
# load-graph status truthfulness — declared lifecycle vs the doc's
# own Decided record (issue #181)
# --------------------------------------------------------------------------

# Audit #140's residual ("what neither got right" #1): no check
# compared a doc's DECLARED lifecycle against its CONTENTS, so a
# tree could carry dozens of docs whose index row or Status line
# read not-started over bodies recording settled decisions, and
# every tool keyed on the lifecycle misfiled them. #178 (in
# flight) validates the vocabulary itself; this section validates
# the one contradiction that is mechanically decidable: the
# declaration says not-started, the doc's own record says ruled.
#
# The settled-decision signal is deliberately narrow — the shape
# the prescription and the starter's templates actually produce
# (docs/doc.md, gameright.core.starter._protocol_doc): a
# ``## Decided`` section carrying a dated ruling as a list item,
# ``- <YYYY-MM-DD> — <the decision, and who made it>``. A section
# entry counts as a ruling only when it is a list item carrying a
# real digit date and no <angle-bracket> placeholder text. That
# is what "filled in" means for the template's own form: the
# unfilled form carries the placeholder ``<YYYY-MM-DD>``, which
# has no digit date and is bracketed, so a starter-laid tree
# passes as laid. A doc merely DISCUSSING options — prose, an
# open-questions list, an undated or placeholder Decided entry —
# carries no ruling and is never flagged: the check flags a
# contradiction between two machine-visible records, not a vibe.
# A design choice recorded only in free prose is the owner's to
# promote into the Decided record; until then there is no second
# signal to contradict the first.
#
# The lifecycle is judged against the tree's OWN declared
# vocabulary: the closed set the folder indexes declare in their
# Status keys (#155 — the words are the adopter's to choose).
# Which declared word means not-started is read off a small
# closed lexicon of not-started spellings (the demo era's
# ``not started`` and the shipped vocabulary's ``open`` among
# them) intersected with the declared set — the check never
# invents a word the tree does not use, and a tree whose
# declared vocabulary contains no not-started word (or declares
# no vocabulary at all) gives the check nothing to judge: it
# degrades silently, exactly as the undeclared routes buckets
# do, rather than passing vacuously over an invented default.
#
# Where the declaration lives follows docs/doc.md: a design
# doc's lifecycle is its row in the design index's
# Doc | Covers | Status tables; a protocol doc's is its row in
# the protocol index and, repeated, its own Status line (a
# design doc's Status line carries its KIND, a separate axis,
# so it is never read as a lifecycle here). A value outside the
# declared vocabulary is #178's drift to fail, not this check's
# to guess at, so only declared words are judged.
#
# Severity is FAIL, matching #178's treatment of a drifted
# Status: a declaration that contradicts the record is the same
# class of lie, and the dated-entry-plus-no-placeholder bar
# keeps the false-positive surface at the template's own fill-in
# line — a doc is flagged only when its author has written a
# dated ruling into the prescribed record and left the earliest
# lifecycle word standing over it.

# The closed lexicon of not-started spellings: a declared
# lifecycle word in this set is the vocabulary's not-started
# state. Deliberately tight — words that can mean merely
# unfinished-but-underway (draft, wip) are not in it, because a
# doc in build may honestly carry rulings; these cannot.
_NOT_STARTED_WORDS = frozenset(
    {"open", "not started", "not-started", "unstarted", "queued"}
)

_DECIDED_HEADING_RE = re.compile(r"^(#{1,6})\s+Decided\b", re.I)
_HEADING_RE = re.compile(r"^(#{1,6})\s")
_STATUS_LINE_RE = re.compile(r"^Status:\s*(.+?)\s*$")
_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_PLACEHOLDER_RE = re.compile(r"<[^>]+>")
_LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*\S)\s*$")
_BACKTICK_RE = re.compile(r"`([^`]+)`")


def _norm_word(text: str) -> str:
    """A lifecycle word normalised for comparison: lowercased,
    punctuation at the edges stripped, whitespace collapsed."""
    word = re.sub(r"\s+", " ", text.strip().lower())
    return word.strip("`'\".,;:()[]")


def _status_key_section(text: str) -> str:
    """The index's Status key section: from its heading to the
    next heading of the same or higher level. An index with no
    such heading declares no vocabulary this check can find.
    The section is located by _status_key_span, the locator the
    vocabulary check's paragraph reader also uses (issue #322)."""
    span = _status_key_span(text)
    if span is None:
        return ""
    start, end = span
    return "\n".join(text.splitlines()[start:end])


def _declared_vocabulary(index_text: str) -> set[str]:
    """The closed lifecycle vocabulary an index declares: the
    backticked words of its Status key. The key also names the
    kind axis's words; they are collected too and simply never
    intersect the not-started lexicon or a Status column value
    this check judges — the axes stay separate by construction,
    since only a lifecycle column / protocol Status line is ever
    compared against the set."""
    section = _status_key_section(index_text)
    return {_norm_word(word) for word in _BACKTICK_RE.findall(section)} - {""}


def _index_lifecycle_rows(index_text: str) -> dict[str, str]:
    """Doc -> lifecycle word from an index's Doc | ... | Status
    tables. Only rows whose Status cell is a single declared
    shape are returned; the caller intersects with the declared
    vocabulary, so a drifted cell is never judged here. The rows
    come from _status_table_rows, the scan the vocabulary check's
    row reader also uses (issue #322). The governing header is
    the last one that named a Doc column beside its Status
    column: a header-shaped row inside a table's body (a body
    row whose Status cell reads "status", say) re-aims the scan
    but does not re-aim this reading, and the scan's None marker
    ends the table in force."""
    rows: dict[str, str] = {}
    governing: tuple[int, int] | None = None
    for event in _status_table_rows(index_text):
        if event is None:
            governing = None
            continue
        header, cells, status_col = event
        lowered = [cell.lower() for cell in header]
        if "doc" in lowered:
            governing = (lowered.index("doc"), status_col)
        if cells is None or governing is None:
            continue
        doc_col, status_col = governing
        if len(cells) > max(doc_col, status_col) and not set(cells[doc_col]) <= set("-: "):
            doc = cells[doc_col].strip("`").strip()
            rows[doc] = _norm_word(cells[status_col])
    return rows


def _status_line_word(text: str, vocabulary: set[str]) -> str | None:
    """The lifecycle word a protocol doc's own Status line
    carries, or None: the longest declared word the line's value
    starts with (``open — decided by …``), searched in the doc's
    head where the prescribed shape puts the line."""
    for line in text.splitlines()[:12]:
        match = _STATUS_LINE_RE.match(line)
        if not match:
            continue
        value = _norm_word(match.group(1))
        best = None
        for word in vocabulary:
            if value == word or value.startswith(word + " ") or value.startswith(word + "—") or value.startswith(word + ","):
                if best is None or len(word) > len(best):
                    best = word
        return best
    return None


def _decided_rulings(text: str) -> list[str]:
    """The settled-decision records a doc carries: dated,
    placeholder-free list entries under a ``## Decided``
    heading, as the entry texts (the date included)."""
    lines = text.splitlines()
    rulings: list[str] = []
    i = 0
    while i < len(lines):
        heading = _DECIDED_HEADING_RE.match(lines[i])
        if not heading:
            i += 1
            continue
        level = len(heading.group(1))
        i += 1
        while i < len(lines):
            inner = _HEADING_RE.match(lines[i])
            if inner and len(inner.group(1)) <= level:
                break
            item = _LIST_ITEM_RE.match(lines[i])
            if item:
                entry = item.group(1)
                if _DATE_RE.search(entry) and not _PLACEHOLDER_RE.search(entry):
                    rulings.append(entry)
            i += 1
    return rulings


def _status_truth_fails(root: Path) -> list[str]:
    """The status-truthfulness fails: docs declared not-started
    (by an index row, or a protocol doc's own Status line) whose
    bodies carry settled-decision records. No declared
    not-started word, no judgement — an empty list, silently."""
    declarations: dict[str, list[tuple[str, str]]] = {}

    def declare(rel: str, word: str, source: str) -> None:
        declarations.setdefault(rel, []).append((word, source))

    vocabularies: dict[str, set[str]] = {}
    for folder in ("design", "protocol"):
        index = root / folder / "README.md"
        if not index.is_file():
            continue
        text = index.read_text(encoding="utf-8-sig", errors="replace")
        vocabulary = _declared_vocabulary(text)
        vocabularies[folder] = vocabulary
        not_started = vocabulary & _NOT_STARTED_WORDS
        if not not_started:
            continue
        for doc, word in _index_lifecycle_rows(text).items():
            if word in not_started and doc.endswith(".md"):
                declare(doc, word, f"{folder}/README.md index row")

    protocol_vocab = vocabularies.get("protocol") or vocabularies.get("design") or set()
    not_started = protocol_vocab & _NOT_STARTED_WORDS
    protocol_dir = root / "protocol"
    if not_started and protocol_dir.is_dir():
        for path in sorted(protocol_dir.rglob("*.md")):
            rel = _rel(root, path)
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            word = _status_line_word(text, protocol_vocab)
            if word in not_started:
                declare(rel, word, "its Status line")

    fails: list[str] = []
    for rel in sorted(declarations):
        path = root / rel
        if not path.is_file():
            continue  # a dangling row is the index checks' finding, not this one's
        rulings = _decided_rulings(
            path.read_text(encoding="utf-8-sig", errors="replace")
        )
        if not rulings:
            continue
        word, source = declarations[rel][0]
        first = rulings[0]
        date = _DATE_RE.search(first)
        fails.append(
            f"status truthfulness: {rel} is declared {word} "
            f"({source}) but its Decided record carries a settled "
            f"decision dated {date.group(0) if date else ''}: "
            f"{first[:120]} — a doc resting on a ruling is not "
            f"{word}; move its lifecycle on, or the record does "
            "not belong in it"
        )
    return fails


def load_graph(root: Path) -> Found:
    """Routes vs docs: routed docs exist; design docs are routed;
    and where the folder indexes declare the status vocabularies,
    the routed docs' Status headers and the indexes' Status
    columns use only the declared words (issue #178)."""
    if not root.is_dir():
        return _missing_root(root, "routes")
    routes_path = root / "design" / "routes.yaml"
    if not routes_path.exists():
        return Found(
            lines=[
                f"No routes file at design/routes.yaml under {root}.",
                "Load-graph checks a tree whose design docs are routed from "
                "design/routes.yaml (the game repos carry one; this tools "
                "repo does not).",
            ],
            fields={"found": 0},
        )
    docs: list[str] = []
    design_dir = root / "design"
    if design_dir.is_dir():
        for path in sorted(design_dir.rglob("*.md")):
            rel = _rel(root, path)
            if not rel.startswith(DOC_SKIP_PREFIXES):
                docs.append(rel)
    if not routes_path.is_file():
        return Found(
            lines=[
                "load-graph: design/routes.yaml is not a file",
                "FAIL\tdesign/routes.yaml is a directory, not a file: "
                "no routes were read",
            ],
            status="FAIL",
            fields={"doors": 0, "jobs": 0, "docs": len(docs), "problems": 1},
        )
    data, problem = read_routes(routes_path)
    if problem:
        # A present-but-unreadable routes file is a problem in its own
        # right: the cross-checks below would run over an empty map and
        # either pass vacuously (a doc-less tree) or name only the
        # symptom (unrouted docs), never the unreadable root cause.
        return Found(
            lines=[
                "load-graph: design/routes.yaml could not be read",
                f"FAIL\t{problem}",
            ],
            status="FAIL",
            fields={"doors": 0, "jobs": 0, "docs": len(docs), "problems": 1},
        )
    text = routes_path.read_text(encoding="utf-8-sig", errors="replace")
    doors = data.get("doors") if isinstance(data.get("doors"), dict) else {}
    gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}

    fails: list[str] = []
    door_files: dict[str, str] = {}
    for name, spec in sorted(doors.items()):
        if isinstance(spec, dict) and spec.get("file"):
            target = str(spec["file"])
            if target in door_files:
                fails.append(f"duplicate door file: {target} ({door_files[target]}, {name})")
            door_files[target] = name

    referenced = set(_ROUTE_REF_RE.findall(text))
    for rel in sorted(referenced):
        if not (root / rel).is_file():
            fails.append(f"routes names a doc that is not in the tree: {rel}")

    for rel in docs:
        if rel not in referenced:
            fails.append(f"design doc not routed in routes.yaml: {rel}")

    index_lines: list[str] = []
    index_rows = 0
    indexes = 0
    for folder in _INDEX_FOLDERS:
        lines_i, fails_i, rows_i, present = _index_agreement(root, folder)
        index_lines += lines_i
        fails += fails_i
        index_rows += rows_i
        if present:
            indexes += 1

    job_count = 0
    for name, spec in sorted(doors.items()):
        jobs, problem = routes_jobs(spec)
        if problem:
            fails.append(f"door {name}: {problem}")
        job_count += len(jobs)
    bucket_fails, bucket_count = _bucket_fails(root, data)
    fails.extend(bucket_fails)
    vocab_problems, vocab_notes = _status_vocabulary_problems(
        root, docs, referenced
    )
    fails += vocab_problems
    truth_fails = _status_truth_fails(root)
    fails.extend(truth_fails)
    lines = [
        f"load-graph: {len(doors)} doors, {job_count} jobs, {len(gates)} gates, "
        f"{len(docs)} design docs, {bucket_count} routes buckets declared"
    ]
    lines += vocab_notes
    lines += index_lines
    lines += [f"FAIL\t{fail}" for fail in fails]
    if not fails:
        lines.append("every routed doc exists and every design doc is routed")
        if indexes:
            lines.append("every index row resolves and every indexed folder's docs carry a row")
    return Found(
        lines=lines,
        status="FAIL" if fails else "PASS",
        fields={
            "doors": len(doors),
            "jobs": job_count,
            "docs": len(docs),
            "buckets": bucket_count,
            "untruthful": len(truth_fails),
            "problems": len(fails),
            "indexes": indexes,
            "index_rows": index_rows,
        },
    )


# --------------------------------------------------------------------------
# index agreement — the folder indexes vs the filesystem (issue #179)
# --------------------------------------------------------------------------

# The two folder indexes the design system prescribes (docs/doc.md):
# design/README.md and protocol/README.md. The routes half of their
# agreement has been checked since the beginning (above); the tables
# themselves were not — a renamed or deleted doc left a dangling row
# every check passed, and a doc added without a row was invisible to
# the index's readers (audit #140, "what neither got right" #2).
# load-graph owns this half because it already reads the routes and
# index surface of the same system.
_INDEX_FOLDERS = ("design", "protocol")

# The exempt buckets, shared with the routes rule above (and with
# the starter's corpus rule): task files belong to the task command,
# refs are per-task evidence, changelog notes belong to the
# changelog scheme — none of them is the folder index's business,
# so no second exemption list is invented here.
_INDEX_EXEMPT_BUCKETS = ("changelog", "refs", "tasks")

# A path named in an index cell: a foldered path to a file, a bare
# doc filename, or a folder path ending in a slash.
_INDEX_REF_RE = re.compile(
    r"(?:[\w.\-]+/)+[\w.\-]+\.[\w]+"
    r"|[\w.\-]+\.(?:md|yaml|yml)"
    r"|(?:[\w.\-]+/)+"
)
_INDEX_LINK_RE = re.compile(r"\]\(([^)\s]+)\)")


def _index_tables(text: str) -> list[tuple[list[str], list[list[str]]]]:
    """The markdown tables in a file: (headers, rows) per table."""
    tables: list[list[str]] = []
    block: list[str] = []
    for line in text.splitlines() + [""]:
        if line.lstrip().startswith("|"):
            block.append(line.strip())
        elif block:
            tables.append(block)
            block = []
    out: list[tuple[list[str], list[list[str]]]] = []
    for block in tables:
        rows = [
            [cell.strip() for cell in line.strip("|").split("|")]
            for line in block
        ]
        if len(rows) < 2:
            continue
        headers, body = rows[0], rows[1:]
        if body and all(
            cell and set(cell) <= set("-: ") and "-" in cell for cell in body[0]
        ):
            body = body[1:]
        out.append((headers, body))
    return out


def _index_ref(cell: str) -> str | None:
    """The tree path an index cell names, or None when the cell
    names no single file: prose names nothing, and a wildcard
    (``protocol/*.md``) or placeholder (``design/tasks/<id>.md``)
    is a pattern, not one row's claim on one doc."""
    if "<" in cell or "*" in cell:
        return None
    link = _INDEX_LINK_RE.search(cell)
    if link:
        return link.group(1).strip("` ")
    match = _INDEX_REF_RE.search(cell.replace("`", " "))
    return match.group(0) if match else None


def _index_ref_column(headers: list[str]) -> int | None:
    """Which column of a table names the docs it governs, or None
    when the table is not an index table. The Doc tables (``Doc |
    What it is``, ``Doc | Covers | Status``) govern; the design
    index's topic lookup (``When … | File``) names its docs too, so
    it counts for agreement. The index's other tables — a status
    key, the protocol index's authored/generated classification —
    name vocabulary and provenance, not the folder's docs, and are
    not this check's business."""
    lowered = [header.strip().lower() for header in headers]
    if "doc" in lowered:
        return lowered.index("doc")
    if len(lowered) == 2 and lowered[1] == "file":
        return 1
    return None


def _resolve_index_ref(root: Path, folder: str, ref: str) -> str | None:
    """Resolve an index cell's path to a tree-relative path, or
    None when nothing it names is in the tree. A cell may spell
    its path from the tree root (``design/overview.md``; the
    protocol index's ``AGENTS.md`` row) or from its own folder (a
    bare ``overview.md``); both spellings are tried, root first."""
    candidates = [ref]
    if "/" not in ref.rstrip("/"):
        candidates.append(f"{folder}/{ref}")
    for candidate in candidates:
        target = root / candidate
        if ref.endswith("/"):
            if target.is_dir():
                return candidate.rstrip("/")
        elif target.is_file():
            return candidate
    return None


def _index_agreement(
    root: Path, folder: str
) -> tuple[list[str], list[str], int, bool]:
    """One folder's index vs its files: (lines, fails, rows, present).

    Every governing row's Doc cell must resolve to a real file, and
    every doc the folder carries must carry a row. A doc rowed
    twice in one table fails as a duplicate — one table claiming a
    doc twice leaves its Covers/Status ambiguous, the code-map's
    duplicate discipline — while the same doc named by two
    different tables (a foundation table and the topic lookup) is
    the prescribed shape, not a conflict. A folder with no index
    degrades to a plain line, not a failure: the surfaces are
    à la carte, so an unadopted index is a fact to state, never a
    violation, and never a vacuous PASS over an empty universe."""
    index_rel = f"{folder}/README.md"
    folder_path = root / folder
    if not folder_path.is_dir():
        return [], [], 0, False
    index_path = folder_path / "README.md"
    if not index_path.exists():
        return (
            [
                f"index {index_rel}: not present — the {folder} index "
                "is not adopted here, so its agreement is not checked"
            ],
            [],
            0,
            False,
        )
    if not index_path.is_file():
        return (
            [],
            [f"index {index_rel} is a directory, not a file: no index rows were read"],
            0,
            False,
        )
    text = index_path.read_text(encoding="utf-8-sig", errors="replace")
    covered: set[str] = set()
    covered_dirs: list[str] = []
    fails: list[str] = []
    row_count = 0
    for headers, rows in _index_tables(text):
        column = _index_ref_column(headers)
        if column is None:
            continue
        seen: dict[str, int] = {}
        for row in rows:
            if column >= len(row):
                continue
            ref = _index_ref(row[column])
            if ref is None:
                continue
            row_count += 1
            resolved = _resolve_index_ref(root, folder, ref)
            seen[resolved or ref] = seen.get(resolved or ref, 0) + 1
            if resolved is None:
                fails.append(
                    f"index row in {index_rel} names a doc that is "
                    f"not in the tree: {ref}"
                )
            elif ref.endswith("/"):
                covered_dirs.append(resolved)
            else:
                covered.add(resolved)
        for target, count in sorted(seen.items()):
            if count > 1:
                fails.append(
                    f"index row in {index_rel} names {target} {count} "
                    "times in one table: one row per doc"
                )
    exempt = tuple(f"{folder}/{bucket}/" for bucket in _INDEX_EXEMPT_BUCKETS)
    docs: list[str] = []
    for path in sorted(folder_path.rglob("*.md")):
        rel = _rel(root, path)
        if path.name == "README.md":
            # An index itself — this folder's, or a subfolder's own
            # front door — is the naming system, not a doc it names.
            continue
        if rel.startswith(exempt):
            continue
        docs.append(rel)
    for rel in docs:
        if rel in covered or any(
            rel == folder_row or rel.startswith(folder_row + "/")
            for folder_row in covered_dirs
        ):
            continue
        fails.append(f"doc carries no row in {index_rel}: {rel}")
    return [f"index {index_rel}: {row_count} rows, {len(docs)} docs"], fails, row_count, True


# --------------------------------------------------------------------------
# contracts — the CLI contract (demo: tool-cli)
# --------------------------------------------------------------------------


def contracts_check(registry: Registry | None = None) -> Found:
    """Every registered command resolves, parses, and is uniquely named."""
    registry = registry if registry is not None else load_registry()
    from gameright.core import cli as cli_module

    commands = registry.commands()
    problems: list[str] = []

    for command in commands:
        if not command.help.strip():
            problems.append(f"{command.id}: missing help text")
        module_name, _, func_name = command.handler.partition(":")
        try:
            module = importlib.import_module(module_name)
            target = getattr(module, func_name, None)
        except Exception as exc:  # a handler that cannot import is a finding
            problems.append(
                f"{command.id}: handler {command.handler} does not import "
                f"({exc.__class__.__name__}: {exc})"
            )
            continue
        if not callable(target):
            problems.append(f"{command.id}: handler {command.handler} is not callable")

    for key in ("id", "tool_name"):
        seen: set[str] = set()
        for command in commands:
            value = getattr(command, key)
            if value in seen:
                problems.append(f"duplicate {key}: {value}")
            seen.add(value)

    parser = cli_module.build_parser(registry)
    group_action = next((a for a in parser._actions if a.dest == "group"), None)
    if group_action is None or not group_action.choices:
        problems.append("the CLI parser has no group subparsers")
    else:
        from gameright.core.registry import GROUP_NAMES

        for group in GROUP_NAMES:
            group_parser = group_action.choices.get(group)
            if group_parser is None:
                problems.append(f"the CLI parser has no {group} group")
                continue
            command_action = next(
                (a for a in group_parser._actions if a.dest == "command"), None
            )
            parsed = sorted(command_action.choices) if command_action else []
            expected = sorted(c.name for c in registry.commands(group))
            if parsed != expected:
                problems.append(
                    f"CLI parser commands for {group} differ from the registry: "
                    f"parser={parsed} registry={expected}"
                )

    lines = [f"contracts: {len(commands)} commands checked"]
    lines += [f"FAIL\t{problem}" for problem in problems]
    if not problems:
        lines.append(
            "every handler resolves, every command is in the CLI parser, "
            "MCP tool names are unique"
        )
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={"commands": len(commands), "problems": len(problems)},
    )


# --------------------------------------------------------------------------
# catalogs — generated surfaces and doc references (demo: tool-docs)
# --------------------------------------------------------------------------


def _ref_re(registry: Registry) -> re.Pattern:
    """The ``gameright <group> <command>`` doc-reference pattern.

    The group set is derived from the registry itself: the hardcoded
    list this replaces (look|prove|shot|ship|doc) silently stopped
    covering the media, lint and img groups, so references to those
    commands were never checked."""
    groups = sorted({c.group for c in registry.commands()})
    return re.compile(
        r"gameright\s+(" + "|".join(map(re.escape, groups)) + r")\s+([a-z][a-z0-9-]*)"
    )


_RELEASE_HEADING_RE = re.compile(r"## \[?\d")


def _changelog_current(text: str) -> str:
    """A CHANGELOG.md's current surface: everything above the first
    release heading (``## M.m.p`` / ``## [M.m.p]``). Below that heading
    the file is assembled history, not live documentation."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if _RELEASE_HEADING_RE.match(line):
            return "\n".join(lines[:i])
    return text


def catalogs_check(root: Path, registry: Registry | None = None) -> Found:
    """A tree's generated surfaces match the registry; its docs' ``gameright``
    command references name real commands. A CHANGELOG.md is scanned
    only down to its first release heading — the assembled history
    below it legitimately names retired commands."""
    if not root.is_dir():
        return _missing_root(root, "catalogs")
    registry = registry if registry is not None else load_registry()
    problems: list[str] = []
    notes: list[str] = []

    stale: list[str] = []
    if (root / "generated").is_dir():
        stale = _generate.stale_files(root, registry)
        for name in stale:
            problems.append(
                f"generated/{name} is stale against the registry (regenerate it)"
            )
    else:
        notes.append(
            "no generated/ folder in this tree — the generated-surface "
            "check does not apply here"
        )

    ref_re = _ref_re(registry)
    known = {(c.group, c.name) for c in registry.commands()}
    refs = 0
    bad_refs: set[str] = set()
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if not name.endswith(".md"):
                continue
            text = (dirpath / name).read_text(encoding="utf-8-sig", errors="replace")
            if name.lower() == "changelog.md":
                # A changelog's assembled release sections are history:
                # they record commands that have since been retired or
                # renamed (this repo's own 0.1.1 section records the
                # retirement of `gameright ship hash`). Only the current
                # surface — the preamble and any unreleased section
                # above the first release heading — is live material
                # whose references must name real commands.
                text = _changelog_current(text)
            for match in ref_re.finditer(text):
                refs += 1
                if (match.group(1), match.group(2)) not in known:
                    bad_refs.add(
                        f"{_rel(root, dirpath / name)}: `gameright {match.group(1)} "
                        f"{match.group(2)}` is not a registered command"
                    )
    problems += sorted(bad_refs)

    lines = [
        f"catalogs: {refs} gameright command references in docs, "
        f"{len(stale)} stale generated files"
    ]
    lines += notes
    lines += [f"FAIL\t{problem}" for problem in problems]
    if not problems:
        lines.append(
            "generated surfaces are current and every gameright reference "
            "names a real command"
        )
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={"refs": refs, "stale": len(stale), "problems": len(problems)},
    )


# --------------------------------------------------------------------------
# selftests — run a target repo's own selftests
# --------------------------------------------------------------------------

# A selftest that cannot run because an optional executable or module is
# missing is a SKIP, never a FAIL (demo: check_selftests classify).
_SKIP_RE = re.compile(
    r"ModuleNotFoundError: No module named '[\w.]+'"
    r"|No such file or directory: '[^']*(?:godot|grok|ffmpeg|ffprobe|tesseract"
    r"|chrome|chromium|msedge)[^']*'"
    r"|RESULT SKIP\b",
    re.I,
)

_DISCOVER_MAX_BYTES = 2_000_000

# An actual main guard, not a prose mention of one: this module's own
# source talks about ``__main__`` blocks and --selftest in its docs, and
# a substring test would discover (and run) the checker itself.
_MAIN_GUARD_RE = re.compile(r"^if __name__ == ['\"]__main__['\"]", re.M)

# A real --selftest flag, the demo's own test (check_prove SELFTEST_FLAG):
# an add_argument('--selftest'...) call or a '--selftest' in sys.argv
# test — not a prose or dispatch-table mention of the word.
_SELFTEST_FLAG_RE = re.compile(
    r"""^\s*(?:\w+\.add_argument\(\s*['"]--selftest|.*['"]--selftest['"]\s+in\s+(?:sys\.)?argv\b)""",
    re.M,
)

# Entry dispatchers (a COMMANDS/MODULE table) carry their subcommands'
# flags in prose; the flags live in the modules they dispatch to.
_DISPATCHER_RE = re.compile(r"^(?:COMMANDS|MODULE)\s*=", re.M)


def _classify(rc: int | None, text: str) -> tuple[str, str]:
    if rc is None:
        return "FAIL", "timeout"
    match = _SKIP_RE.search(text)
    if rc == 0:
        if match and match.group(0).upper().startswith("RESULT SKIP"):
            return "SKIP", match.group(0).strip()[:120]
        return "PASS", ""
    if match:
        return "SKIP", match.group(0).strip()[:120]
    lines = [line for line in text.splitlines() if line.strip()]
    # With a traceback, the detail is the exception line after it, not
    # the "Traceback" header or an earlier planted failure (demo's rule).
    tb = max(
        (i for i, line in enumerate(lines) if line.startswith("Traceback")),
        default=-1,
    )
    if tb >= 0:
        exc = [line for line in lines[tb + 1:] if not line[:1].isspace()]
        if exc:
            return "FAIL", ("Traceback: " + exc[0].strip())[:160]
    first = next(
        (line for line in lines if re.search(r"FAIL|Error|Traceback", line)),
        lines[-1] if lines else f"exit {rc}",
    )
    return "FAIL", first.strip()[:160]


def _run(root: Path, argv: list[str], timeout: int) -> tuple[str, str, float]:
    start = time.time()
    try:
        proc = subprocess.run(
            argv,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        status, why = _classify(proc.returncode, proc.stdout + "\n" + proc.stderr)
    except subprocess.TimeoutExpired:
        status, why = _classify(None, "")
    except OSError as exc:
        status, why = "SKIP", f"could not run: {exc}"[:120]
    return status, why, time.time() - start


def discover_selftests(root: Path) -> list[tuple[str, list[str]]]:
    """Standalone ``--selftest`` scripts: any .py outside a tests/
    folder that advertises the flag and has a ``__main__`` block. Test
    files are run through unittest discovery instead — a tests/ folder
    excludes its files wherever it sits in the tree (a path component,
    not a leading prefix: packages/<pkg>/tests/ counts too)."""
    items: list[tuple[str, list[str]]] = []
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if not name.endswith(".py"):
                continue
            path = dirpath / name
            rel = _rel(root, path)
            if "tests" in Path(rel).parts:
                continue
            try:
                if path.stat().st_size > _DISCOVER_MAX_BYTES:
                    continue
                src = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if (
                _SELFTEST_FLAG_RE.search(src)
                and _MAIN_GUARD_RE.search(src)
                and not _DISPATCHER_RE.search(src)
            ):
                items.append((rel, [sys.executable, rel, "--selftest"]))
    return sorted(items)


def _git_status(root: Path) -> str | None:
    code, out, _err = _git(root, "status", "--porcelain", "--untracked-files=all")
    return out if code == 0 else None


def _negative_timeout(timeout: int) -> Found | None:
    """The refusal for a negative --timeout, or None when it is sane.

    A negative timeout expires before anything runs, so every check
    would report a timeout that never happened — the same silent
    acceptance the negative thresholds had (round-14 audit F1 sweep).
    """
    if timeout >= 0:
        return None
    return Found(
        lines=[
            f"--timeout must be 0 or more, got {timeout}: a negative "
            "timeout expires before anything runs, so every check "
            "would report a timeout that never happened. "
            "Nothing was run."
        ],
        status="FAIL",
        fields={"error": "negative-timeout", "timeout": timeout},
    )


def selftests_run(root: Path, *, timeout: int = 120) -> Found:
    """Run the target's unittest suite and its --selftest scripts."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    if not root.is_dir():
        return _missing_root(root, "selftests")
    before = _git_status(root)

    rows: list[tuple[str, str, str, float]] = []
    tests_dir = root / "tests"
    if tests_dir.is_dir() and any(tests_dir.glob("test_*.py")):
        status, why, secs = _run(
            root, [sys.executable, "-m", "unittest", "discover", "-s", "tests"], timeout
        )
        rows.append((status, "tests/ (unittest discover)", why, secs))
    for rel, argv in discover_selftests(root):
        status, why, secs = _run(root, argv, timeout)
        rows.append((status, rel, why, secs))

    if not rows:
        return Found(
            lines=[
                f"No selftests found under {root}: no tests/test_*.py and "
                "no --selftest scripts.",
                "Nothing was run; a tree without selftests is not a failure.",
            ],
            fields={"run": 0},
        )

    tree_changed = before is not None and _git_status(root) != before
    lines = [
        f"{status:4} {secs:5.1f}s {label}" + (f" :: {why}" if why else "")
        for status, label, why, secs in rows
    ]
    if tree_changed:
        lines.append(
            "FAIL\tthe sweep changed the working tree "
            "(git status differs before/after)"
        )
    elif before is None:
        lines.append(
            "NOTE\tthe dirty-tree guard did not run: git status is "
            "unavailable at this root (not a git working tree), so a "
            "sweep that writes files would not be caught"
        )
    counts = {key: sum(1 for row in rows if row[0] == key) for key in ("PASS", "FAIL", "SKIP")}
    failed = counts["FAIL"] + (1 if tree_changed else 0)
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={
            "run": len(rows),
            "passed": counts["PASS"],
            "failed": failed,
            "skipped": counts["SKIP"],
            "tree_guard": "git" if before is not None else "none",
        },
    )


# --------------------------------------------------------------------------
# prove rules — the umbrella's selection as per-repo data (issue #277)
# --------------------------------------------------------------------------

PROVE_RULES_FILE = "design/prove_rules.yaml"

# The failure classes a check's failures can carry (demo:
# check_prove's DRIFT / CLAIM / STALE). They are verdict vocabulary,
# not severities — they say what *kind* of disagreement a failure is,
# so a reader (or another agent's procedure) can key on the kind:
#
#   drift  a derived surface no longer matches the source it derives
#          from: generated files stale against the registry, routes
#          naming docs that are not in the tree, the CLI parser
#          missing a registered command.
#   claim  a doc's claim about itself disagrees with its own record:
#          a lifecycle declared not-started over a body carrying a
#          settled decision, a status word outside the vocabulary
#          the tree's indexes declare.
#   stale  a surface goes on naming a thing that has been superseded
#          or retired: docs invoking a ``gameright`` command that
#          no longer exists.
#
# A check whose failures are none of these — the size caps, the
# tree's own selftests, the runtime gate — carries no class: its
# failures are plain failures, and dressing them in a class would
# claim a semantics they do not have.
FAILURE_CLASSES = ("drift", "claim", "stale")

# The checks the umbrella can select, in its long-standing run order.
# script-cap and gd-load live on the Godot side; the umbrella reaches
# them by name, so the ruleset names them too.
PROVE_CHECK_NAMES = (
    "script-cap",
    "gd-load",
    "file-cap",
    "load-graph",
    "docs-size",
    "contracts",
    "catalogs",
    "selftests",
)

# The default ruleset: what a tree with no design/prove_rules.yaml
# gets. The triggers stay the built-in conditions in prove_diff
# (they are conditions on the change set's shape, not data); the
# data here is each check's failure classes and, for docs-size, its
# limit and its tiers. A tree's ruleset overrides entries per
# check — it can disable a check, replace its trigger with `when`
# path patterns, reclass its failures, retune the docs-size
# limit, and declare docs-size tiers (issue #279).
DEFAULT_PROVE_RULES: dict[str, dict] = {
    "script-cap": {"classes": ()},
    "gd-load": {"classes": ()},
    "file-cap": {"classes": ()},
    "load-graph": {"classes": ("claim", "drift")},
    "docs-size": {"classes": (), "limit": DOCS_SIZE_BYTES, "tiers": ()},
    "contracts": {"classes": ("drift",)},
    "catalogs": {"classes": ("drift", "stale")},
    "selftests": {"classes": ()},
}

_RULE_ENTRY_KEYS = ("enabled", "when", "classes", "limit", "tiers")


def _prove_rules_problem(text: str) -> str:
    """The first line of prove-rules text the subset parser cannot
    use, or ''. The shared subset scan (found._subset_scan_problem)
    under prove-rules' own noun and clipping: parse_routes skips
    lines it cannot use, so a present-but-unreadable ruleset would
    otherwise read as a partial selection and the umbrella would
    run checks the tree never declared, over a file it never read.
    The scan used to be this file's hand copy of the routes scan;
    the copy is gone, the wording is unchanged."""
    return _subset_scan_problem(text, "prove-rules", lambda line: line[:80])


def _rules_entry(name: str, spec: object) -> tuple[dict | None, str]:
    """One check's merged ruleset entry, or a plain-words problem.

    Starts from the check's default entry and applies the declared
    overrides; anything the format cannot carry is refused here, in
    words, rather than ignored in silence downstream."""
    entry = {
        "enabled": True,
        "when": None,
        "classes": tuple(DEFAULT_PROVE_RULES[name].get("classes", ())),
        "limit": DEFAULT_PROVE_RULES[name].get("limit"),
        "tiers": tuple(DEFAULT_PROVE_RULES[name].get("tiers", ())),
    }
    if not isinstance(spec, dict):
        return None, (
            f"{PROVE_RULES_FILE}: the entry for check {name!r} is "
            f"{spec!r}, not a mapping of settings — write it as a "
            "mapping (enabled / when / classes / limit / tiers), "
            "or as an empty entry to keep the defaults"
        )
    for key in spec:
        if key not in _RULE_ENTRY_KEYS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares "
                f"{key!r}, which is not a prove-rules setting (the "
                "settings are enabled, when, classes, limit, tiers)"
            )
    if "enabled" in spec:
        raw = str(spec["enabled"]).strip().lower()
        if raw not in ("true", "false"):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets enabled "
                f"to {spec['enabled']!r} — write true or false"
            )
        entry["enabled"] = raw == "true"
    if "when" in spec:
        when = spec["when"]
        if not isinstance(when, list) or not all(
            isinstance(item, str) and item.strip() for item in when
        ):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets when to "
                f"{when!r} — write a list of path patterns "
                '(e.g. when: ["*.gd", "scripts/*"])'
            )
        entry["when"] = tuple(when)
    if "classes" in spec:
        classes = spec["classes"]
        if not isinstance(classes, list) or not all(
            isinstance(item, str) for item in classes
        ):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets classes "
                f"to {classes!r} — write a list of failure classes "
                f"(any of: {', '.join(FAILURE_CLASSES)}), or [] for none"
            )
        lowered = tuple(item.strip().lower() for item in classes)
        for item in lowered:
            if item not in FAILURE_CLASSES:
                return None, (
                    f"{PROVE_RULES_FILE}: check {name!r} names "
                    f"failure class {item!r}, which is not one of "
                    f"the classes ({', '.join(FAILURE_CLASSES)})"
                )
        entry["classes"] = lowered
    if "limit" in spec:
        if "limit" not in DEFAULT_PROVE_RULES[name]:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets a limit, "
                "but docs-size is the only check with a limit the "
                "ruleset tunes (the caps' limits live in "
                "design/routes.yaml's file_types)"
            )
        raw = str(spec["limit"]).strip()
        if not raw.isdigit():
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets limit "
                f"to {spec['limit']!r} — write a whole number of bytes"
            )
        entry["limit"] = int(raw)
    if "tiers" in spec:
        if "tiers" not in DEFAULT_PROVE_RULES[name]:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares "
                "tiers, but docs-size is the only check with "
                "tiered budgets — its tiers live beside its limit "
                "here; the caps' second tier lives in "
                "design/routes.yaml's file_types, as `band`"
            )
        tiers, tiers_problem = _rules_tiers(spec["tiers"])
        if tiers_problem:
            return None, tiers_problem
        entry["tiers"] = tiers
    return entry, ""


def _rules_tiers(spec: object) -> tuple[tuple | None, str]:
    """docs-size's declared tiers, validated, or a plain-words
    problem. Each tier is (name, limit, patterns) in declaration
    order — the order is the semantics: a doc is judged under
    the first tier whose patterns match it, so a specific tier
    is declared before a broad one it carves out of. A tier is
    a budget for a kind of doc (the demo's door / sibling /
    hard-stop budgets, issue #279): it carries its own byte
    limit and the path patterns that claim its docs."""
    if not isinstance(spec, dict) or not spec:
        return None, (
            f"{PROVE_RULES_FILE}: docs-size declares tiers as "
            f"{spec!r} — write a mapping of tier names to their "
            "settings (limit / when), or no tiers key at all for "
            "the flat limit"
        )
    tiers = []
    for name, tier_spec in spec.items():
        if not isinstance(name, str) or not name.strip():
            return None, (
                f"{PROVE_RULES_FILE}: docs-size declares a tier "
                f"named {name!r} — write each tier's name as a "
                "plain word (e.g. door, guide, reference)"
            )
        name = name.strip()
        if name == "default":
            return None, (
                f"{PROVE_RULES_FILE}: docs-size declares a tier "
                "named 'default' — that name is taken: the "
                "default tier is the one the ruleset's limit "
                "sets, judging every doc no declared tier claims. "
                "Name the tier for the kind of doc it budgets"
            )
        if not isinstance(tier_spec, dict):
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} is "
                f"{tier_spec!r}, not a mapping of settings — "
                "write it as a mapping (limit / when)"
            )
        for key in tier_spec:
            if key not in ("limit", "when"):
                return None, (
                    f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                    f"declares {key!r}, which is not a tier "
                    "setting (the settings are limit, when)"
                )
        if "limit" not in tier_spec:
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                "sets no limit — a tier is a budget: write its "
                "byte limit"
            )
        raw = str(tier_spec["limit"]).strip()
        if not raw.isdigit():
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                f"sets limit to {tier_spec['limit']!r} — write "
                "a whole number of bytes"
            )
        when = tier_spec.get("when")
        if (
            not isinstance(when, list)
            or not when
            or not all(isinstance(item, str) and item.strip() for item in when)
        ):
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                f"sets when to {when!r} — write a non-empty list "
                "of path patterns naming the docs the tier "
                'claims (e.g. when: ["docs/*.md"]); a tier that '
                "names no paths claims no docs"
            )
        tiers.append((name, int(raw), tuple(when)))
    return tuple(tiers), ""


def prove_ruleset(root: Path) -> tuple[dict | None, str]:
    """(ruleset, problem) for a tree's design/prove_rules.yaml.

    The ruleset is the default ruleset with the file's per-check
    overrides merged over it, keyed by check name; each entry is
    {enabled, when, classes, limit, tiers} (when/limit None when
    the check or the file does not set them; tiers is docs-size's
    declared tier tuple, empty when undeclared). ruleset is None
    when the tree
    carries no ruleset file — the umbrella then runs the defaults
    with exactly its long-standing behaviour and output. A present
    but unreadable or malformed file gives ruleset None and a
    plain-words problem: the umbrella refuses over it rather than
    run a selection the tree did not declare."""
    path = root / PROVE_RULES_FILE
    if not path.exists():
        return None, ""
    if not path.is_file():
        return None, f"{PROVE_RULES_FILE} is a directory, not a file: no rules were read"
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"{PROVE_RULES_FILE} cannot be read: {exc.strerror or exc}"
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, f"{PROVE_RULES_FILE} is not readable UTF-8 text"
    problem = _prove_rules_problem(text)
    if problem:
        return None, f"{PROVE_RULES_FILE} is not readable prove rules: {problem}"
    data = parse_routes(text)
    for key in data:
        if key != "checks":
            return None, (
                f"{PROVE_RULES_FILE}: the top level declares {key!r} "
                "— the only top-level key is 'checks', the mapping "
                "of check names to their settings"
            )
    checks = data.get("checks")
    if not isinstance(checks, dict):
        return None, (
            f"{PROVE_RULES_FILE}: 'checks' is "
            f"{checks!r}, not a mapping of check names to settings"
            if "checks" in data
            else f"{PROVE_RULES_FILE}: no 'checks' mapping — the "
            "ruleset declares its checks under a top-level 'checks:' "
            "mapping of check names to their settings"
        )
    merged: dict[str, dict] = {}
    for name in PROVE_CHECK_NAMES:
        entry, problem = _rules_entry(name, checks.get(name, {}))
        if problem:
            return None, problem
        merged[name] = entry
    for name in checks:
        if name not in DEFAULT_PROVE_RULES:
            return None, (
                f"{PROVE_RULES_FILE}: 'checks' names {name!r}, which "
                "is not a prove check (the checks are "
                f"{', '.join(PROVE_CHECK_NAMES)})"
            )
    return merged, ""


# --------------------------------------------------------------------------
# prove — diff-driven selection over the checks above
# --------------------------------------------------------------------------


def _godot_tool(module_name: str, func_name: str):
    """Resolve one Godot-side prove check from the ``gameright.godot``
    toolset, or None when that toolset is not installed.

    The prove group's Godot half (script-cap in ``gameright.godot``'s
    prove module, the runtime gates in its gates module) lives in
    the Godot toolset since step 5; on any install without it this
    returns None and the caller degrades to a plain-words INFO.
    Lazy and optional on purpose: the Godot checks must not become
    a hard dependency of this package."""
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        return None
    return getattr(module, func_name, None)


def _godot_missing(what: str) -> Found:
    return Found(
        lines=[
            f"{what} needs the Godot toolset (gameright-godot), which "
            "is not installed for this Python.",
            "The prove group's Godot-side checks live there; install "
            "it to run them from the prove umbrella.",
        ],
        fields={"gameright_godot": "missing"},
    )


def _changed_paths(root: Path, range_spec: str | None) -> list[str] | None:
    """Changed paths for a git range, or the working tree when omitted.

    Returns None when git cannot read the range."""
    if range_spec:
        code, out, _err = _git(root, "diff", "--name-only", range_spec)
        if code != 0:
            return None
        return sorted({line for line in out.splitlines() if line.strip()})
    paths: set[str] = set()
    code, out, _err = _git(root, "diff", "--name-only", "HEAD")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    code, out, _err = _git(root, "ls-files", "--others", "--exclude-standard")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    return sorted(paths)


def prove_diff(
    root: Path,
    *,
    range_spec: str | None = None,
    timeout: int = 120,
    registry: Registry | None = None,
    gates: bool = False,
) -> Found:
    """Select the checks a change set needs, run them, one verdict.

    The selection is the built-in default ruleset unless the tree
    declares its own in design/prove_rules.yaml (issue #277): a
    declared ruleset can disable a check, replace its trigger with
    `when` path patterns, retune the docs-size limit, declare
    docs-size tiers (issue #279), and reclass its failures — and
    a failing check's line then carries its failure classes. A
    tree with no ruleset file gets exactly the long-standing
    selection and output."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    if not root.is_dir():
        return _missing_root(root, "a change set")
    code, _, _err = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not a git working tree.",
                "Prove reads the change set from git; pass --root with a "
                "repo checkout.",
            ],
            fields={"checks": 0},
        )
    changed = _changed_paths(root, range_spec)
    if changed is None:
        return Found(
            lines=[
                f"git could not read the range {range_spec!r} in {root}.",
                "Pass --range with a range git understands (e.g. "
                "origin/main...HEAD), or omit it for the working tree.",
            ],
            fields={"checks": 0},
        )

    rules, rules_problem = prove_ruleset(root)
    if rules_problem:
        # A ruleset the umbrella cannot read is refused here, in
        # plain words: running the default selection instead would
        # silently override the tree's own declaration, and running
        # a partial read would select checks the tree never chose.
        return Found(
            lines=[
                "prove: the tree's prove ruleset could not be used; "
                "no checks were run.",
                f"FAIL\t{rules_problem}",
            ],
            status="FAIL",
            fields={
                "changed": len(changed),
                "checks": 0,
                "error": "prove-rules-unusable",
            },
        )

    registry = registry if registry is not None else load_registry()
    has_gd = any(path.endswith(".gd") for path in changed)
    has_docs = any(
        path.startswith("design/") or path.endswith(".md") for path in changed
    )
    has_py = any(path.endswith(".py") for path in changed)
    # file-cap (issue #101) is selected by the tree's configured
    # file types: a change touching a configured extension runs it.
    # The .gd overlap is script-cap's, not file-cap's: when a
    # script-cap command is registered in this registry (the Godot
    # toolset is installed), .gd changes are already script-cap's
    # selection above — and when .gd changes are in the set at all,
    # that selection has run (or degraded) on them — so file-cap
    # never double-runs .gd inside the umbrella. A standalone
    # `prove file-cap` still covers .gd under the default types.
    # A malformed file_types declaration falls back to the default
    # extensions for *selection* only: selecting file-cap then
    # surfaces the declaration problem as its FAIL.
    configured, ft_problem = file_types(root)
    if ft_problem:
        configured = default_file_types()
    cap_exts = {ext for entry in configured for ext in entry.extensions}
    script_cap_registered = any(
        c.group == "prove" and c.name == "script-cap" for c in registry.commands()
    )
    if script_cap_registered or has_gd:
        cap_exts.discard(".gd")
    has_cap = any(
        Path(path).suffix.lower() in cap_exts for path in changed
    )
    # A tools-shaped tree carries the registry surfaces the contracts /
    # catalogs checks apply to. The sniff used to test only for a
    # generated/ folder or the old src/wdbtools layout; since step 4
    # the toolsets live in packages/gameright-* beside the root
    # distribution, so a packages/ row of them is the same signal.
    # (The src/wdbtools clause went with issue #98: the root
    # distribution is a pure metapackage now and lives nowhere.)
    packages_dir = root / "packages"
    tools_shaped = (
        (root / "generated").is_dir()
        or (packages_dir.is_dir() and any(packages_dir.glob("gameright-*")))
    )

    tools_trigger = tools_shaped and (
        has_py or any(p.startswith("generated/") for p in changed)
    )

    # The tree's ruleset, where it declares one (issue #277): an
    # entry disables its check outright, or replaces the built-in
    # trigger above with `when` path patterns matched against the
    # changed paths (fnmatch, * spans folders — the demo's rule).
    # gd-load keeps its --gates switch on top of either trigger:
    # the flag is the operator's say-so for a runtime gate, not a
    # path condition, so a ruleset cannot switch it on by itself.
    def _selected(name: str, builtin: bool) -> bool:
        if rules is None:
            return builtin
        entry = rules[name]
        if not entry["enabled"]:
            return False
        if entry["when"] is not None:
            return any(
                fnmatch.fnmatchcase(path, pattern)
                for path in changed
                for pattern in entry["when"]
            )
        return builtin

    plan: list[tuple[str, Found]] = []

    def run(name: str, found: Found) -> None:
        plan.append((name, found))

    if _selected("script-cap", has_gd):
        script_cap = _godot_tool("gameright.godot.prove", "script_cap")
        if script_cap is None:
            run("script-cap", _godot_missing("script-cap"))
        else:
            run("script-cap", script_cap(root))
    if _selected("gd-load", has_gd) and gates:
        gd_load = _godot_tool("gameright.godot.gates", "gd_load")
        if gd_load is None:
            run("gd-load", _godot_missing("gd-load"))
        else:
            run(
                "gd-load",
                gd_load(root, base=range_spec, timeout=timeout),
            )
    if _selected("file-cap", has_cap):
        run("file-cap", file_cap(root))
    if _selected("load-graph", has_docs):
        run("load-graph", load_graph(root))
    if _selected("docs-size", has_docs):
        if rules is None:
            run("docs-size", docs_size(root))
        else:
            entry = rules["docs-size"]
            run(
                "docs-size",
                docs_size(root, limit=entry["limit"], tiers=entry["tiers"]),
            )
    if _selected("contracts", tools_trigger):
        run("contracts", contracts_check(registry))
    if _selected("catalogs", tools_trigger):
        run("catalogs", catalogs_check(root, registry))
    if _selected("selftests", has_py):
        run("selftests", selftests_run(root, timeout=timeout))

    scope = f"range {range_spec}" if range_spec else "working tree"
    if not plan:
        if rules is not None:
            return Found(
                lines=[
                    f"prove: {len(changed)} changed path(s) in the {scope}; "
                    "no checks selected for them.",
                    f"The tree's ruleset ({PROVE_RULES_FILE}) drove the "
                    "selection: no enabled check's trigger matched the "
                    "changed paths.",
                ],
                fields={
                    "changed": len(changed),
                    "checks": 0,
                    "ruleset": PROVE_RULES_FILE,
                },
            )
        return Found(
            lines=[
                f"prove: {len(changed)} changed path(s) in the {scope}; "
                "no checks selected for them.",
                "Checks are selected by what changed: .gd -> script-cap "
                "(+ gd-load with --gates), a configured file type's "
                "extensions -> file-cap, design/docs -> load-graph + "
                "docs-size, .py -> selftests (+ contracts/catalogs in a "
                "tools-shaped tree).",
            ],
            fields={"changed": len(changed), "checks": 0},
        )

    lines = [
        f"prove: {len(changed)} changed path(s) in the {scope}, "
        f"{len(plan)} check(s) selected"
    ]
    if rules is not None:
        lines.append(
            f"ruleset: {PROVE_RULES_FILE} — the selection and failure "
            "classes are the tree's own; a failing check's line "
            "carries its classes"
        )
    failed = 0
    saw_pass = False
    failed_classes: set[str] = set()
    for name, found in plan:
        label = f"check {name}: {found.status}"
        if rules is not None and found.status == "FAIL" and rules[name]["classes"]:
            label += f" ({', '.join(rules[name]['classes'])})"
            failed_classes.update(rules[name]["classes"])
        lines.append(label)
        if found.status == "FAIL":
            failed += 1
            lines += ["  " + line for line in found.lines]
        elif found.fields.get("gameright_godot") == "missing":
            # A Godot-side check skipped for want of the toolset says
            # why, in plain words — a bare INFO would read as a pass.
            lines += ["  " + line for line in found.lines]
        elif found.status == "PASS":
            saw_pass = True
    status = "FAIL" if failed else ("PASS" if saw_pass else "INFO")
    fields = {"changed": len(changed), "checks": len(plan), "failed": failed}
    if rules is not None:
        fields["ruleset"] = PROVE_RULES_FILE
        fields["failed_classes"] = sorted(failed_classes)
    return Found(
        lines=lines,
        status=status,
        fields=fields,
    )


# --------------------------------------------------------------------------
# handlers — thin registry adapters
# --------------------------------------------------------------------------


def contracts(ctx) -> tuple[str, dict]:
    return _emit(ctx, contracts_check(ctx.registry))


def catalogs(ctx) -> tuple[str, dict]:
    return _emit(ctx, catalogs_check(_root(ctx), ctx.registry))


def load_graph_cmd(ctx) -> tuple[str, dict]:
    return _emit(ctx, load_graph(_root(ctx)))


def docs_size_cmd(ctx) -> tuple[str, dict]:
    save_baseline = getattr(ctx.args, "save_baseline", None) or None
    if bool(getattr(ctx.args, "dupes", False)):
        if save_baseline:
            return _emit(
                ctx,
                Found(
                    lines=[
                        "--save-baseline does not apply to --dupes: the "
                        "repeated-sentence sweep keeps its confessions in "
                        "its allow file (design/doc-dupes-allow.json), "
                        "not in a size baseline. Nothing was written."
                    ],
                    status="FAIL",
                    fields={"error": "save-baseline-with-dupes"},
                ),
            )
        return _emit(
            ctx,
            doc_dupes(
                _root(ctx),
                min_chars=int(
                    getattr(ctx.args, "min_chars", DOC_DUPES_MIN_CHARS)
                    or DOC_DUPES_MIN_CHARS
                ),
                allow_rel=getattr(ctx.args, "allow", None) or DOC_DUPES_ALLOW,
            ),
        )
    if save_baseline:
        # A size baseline records debt judged under the tree's
        # budgets, so saving one runs the tier judgement the
        # umbrella runs — the flat standalone sweep judges nothing.
        rules, problem = prove_ruleset(_root(ctx))
        if problem:
            return _emit(
                ctx,
                Found(
                    lines=[
                        "docs-size: the tree's prove ruleset could not "
                        f"be used: {problem}",
                        "A size baseline records the debt the ruleset's "
                        "tiers judge; fix the ruleset (or remove it) "
                        "before saving one. Nothing was written.",
                    ],
                    status="FAIL",
                    fields={"error": "prove-rules-unusable"},
                ),
            )
        if rules is None:
            return _emit(
                ctx,
                Found(
                    lines=[
                        f"docs-size: this tree declares no prove ruleset "
                        f"({PROVE_RULES_FILE}), so its docs are judged "
                        "under no tiers and there is no budget debt for "
                        "a baseline to record. Declare the ruleset "
                        "first. Nothing was written."
                    ],
                    status="FAIL",
                    fields={"error": "no-ruleset"},
                ),
            )
        entry = rules["docs-size"]
        return _emit(
            ctx,
            docs_size(
                _root(ctx),
                limit=entry["limit"],
                tiers=entry["tiers"],
                save_baseline=save_baseline,
            ),
        )
    return _emit(
        ctx,
        docs_size(
            _root(ctx),
            limit=int(getattr(ctx.args, "limit", DOCS_SIZE_BYTES) or DOCS_SIZE_BYTES),
            list_all=bool(getattr(ctx.args, "all", False)),
            baseline=getattr(ctx.args, "baseline", None),
        ),
    )


def file_cap_cmd(ctx) -> tuple[str, dict]:
    raw_limit = getattr(ctx.args, "limit", None)
    type_name = getattr(ctx.args, "type", None) or None
    limit = int(raw_limit) if raw_limit is not None else None
    save_baseline = getattr(ctx.args, "save_baseline", None) or None
    if save_baseline and (type_name is not None or limit is not None):
        return _emit(
            ctx,
            Found(
                lines=[
                    "--save-baseline does not take a --type/--limit "
                    "slice: the baseline records the whole standing "
                    "debt under the declared caps, and a slice would "
                    "record only part of it as if it were the whole. "
                    "Re-run without --type/--limit. Nothing was written."
                ],
                status="FAIL",
                fields={"error": "save-baseline-with-slice"},
            ),
        )
    return _emit(
        ctx,
        file_cap(
            _root(ctx),
            type_name=type_name,
            limit=limit,
            baseline=getattr(ctx.args, "baseline", None),
            save_baseline=save_baseline,
        ),
    )


def selftests(ctx) -> tuple[str, dict]:
    return _emit(
        ctx, selftests_run(_root(ctx), timeout=int(getattr(ctx.args, "timeout", 120) or 120))
    )


def prove(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        prove_diff(
            _root(ctx),
            range_spec=getattr(ctx.args, "range", None),
            timeout=int(getattr(ctx.args, "timeout", 120) or 120),
            registry=ctx.registry,
            gates=bool(getattr(ctx.args, "gates", False)),
        ),
    )
