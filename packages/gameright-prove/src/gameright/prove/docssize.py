"""docs-size — the doc size sweep, and its --dupes mode.

The size half lists docs at or over their tier budgets; the
--dupes half (issue #282) is the repeated-sentence sweep. Split
out of ``prove.py`` along the check boundaries (issue #307);
semantics unchanged.
"""
from __future__ import annotations

import fnmatch
import json
import re
from pathlib import Path

from gameright.core.found import Found, _missing_root, _rel
from gameright.core.doclayout import canonical_rel, doc_dir, under
from .trackedfiles import repo_files

from .baselines import (
    DOCS_BASELINE,
    _baseline_fields,
    _baseline_lines,
    _baseline_split,
    _change_baseline_lines,
    _change_component_baseline_lines,
    _component_baseline_fields,
    _component_baseline_lines,
    _load_size_baseline,
    _write_size_baseline,
    _write_size_baseline_at_landing,
    baseline_base_problems,
    change_baseline,
    landing_claims,
)


# The demo's docs-size default: docs at or over 8 KB are listed OVER.
DOCS_SIZE_BYTES = 8_000

# Doc folders whose size is not the sweep's business (demo: SIZE_SKIP).
DOC_SKIP_PREFIXES = ("design/changelog/", "design/refs/", "design/tasks/")


# --------------------------------------------------------------------------
# docs-size — the doc size sweep
# --------------------------------------------------------------------------


def _doc_files(root: Path) -> list[Path]:
    """The docs the sweep judges: the root's Markdown files and
    every Markdown file under the four documentation folders the
    layout resolver places (design, protocol, state, docs) and
    under .grok/skills. Only files the repository carries count,
    and the exempt files (the changelog and generated files,
    ROADMAP.md among them) are left out (issue #1942)."""
    bases = ["design", "protocol", "state", "docs"]
    folders = [doc_dir(root, kind) for kind in bases]
    out: list[Path] = list(root.glob("*.md"))
    for folder in folders + [root / ".grok/skills"]:
        if folder.is_dir():
            out += list(folder.rglob("*.md"))
    carried = repo_files(root)
    result = []
    for path in set(out):
        if not path.is_file():
            continue
        rel = _rel(root, path)
        if carried is not None and rel not in carried:
            continue
        if under(root, rel, *DOC_SKIP_PREFIXES) or _doc_exempt(root, rel):
            continue
        result.append(path)
    return sorted(result)


def _doc_exempt(root: Path, rel: str) -> bool:
    """Whether rel is a changelog or generated file, which no
    docs budget judges."""
    canon = canonical_rel(root, rel)
    name = canon.rsplit("/", 1)[-1]
    return (
        name == "CHANGELOG.md"
        or canon == "ROADMAP.md"
        or canon.startswith("generated/")
        or canon.startswith("changelog/")
    )


def _doc_tier(tiers: tuple, rel: str, root: Path | None = None) -> tuple[str, int] | None:
    """The (name, limit) of the first declared tier whose path
    patterns match rel, or None when no tier claims the doc.

    First declared match wins: the declaration order is the
    semantics, so a specific tier named before a broad one
    judges the docs they share."""
    canon = canonical_rel(root, rel) if root is not None else rel
    for name, tier_limit, patterns in tiers:
        if any(
            fnmatch.fnmatchcase(rel, pattern) or fnmatch.fnmatchcase(canon, pattern)
            for pattern in patterns
        ):
            return name, tier_limit
    return None


def docs_size(
    root: Path,
    *,
    limit: int = DOCS_SIZE_BYTES,
    tiers: tuple = (),
    components: tuple = (),
    list_all: bool = False,
    baseline: str | None = None,
    save_baseline: str | None = None,
    allow_raise: tuple[str, str] | None = None,
    baseline_base: str | None = None,
    landing_with: str | None = None,
    change_base: str | None = None,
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
    nothing, so there is no verdict to ratchet.

    A re-save is refused when it would raise an entry or add
    one the baseline never recorded (issue #472), unless
    `allow_raise` carries the deliberate raise's (reason,
    issue), which is then recorded on each raised entry. And
    `baseline_base` names a git ref the standing baseline is
    also judged against — the base check of the same issue:
    upward moves since the ref must be covered by the raise
    records standing on the entries.

    The component tier (issue #748) rides the same ratchet in
    tiers mode: `components` names declared subsystems — each
    a (name, path patterns) pair from the tree's prove
    ruleset, beside its tiers — and the sweep totals the
    bytes of each component's docs, printed as COMPONENT
    rows. With a baseline standing, each total is banked in
    the same file as a component record and judged by the
    same standing / new / grown / stale split, so a doc
    subsystem's growth is judged as a whole while every doc
    stays under its own tier budget. A component carries no
    declared limit: the banked total is the budget, and
    raising it takes the same deliberate raise as any entry.
    The flat sweep totals nothing — it carries no baseline,
    so there is no verdict for a total to join.

    With `landing_with` naming the incoming ref of a merge,
    the save is a landing derivation instead (issue #661):
    the baseline is recomputed from this tree's measurements
    judged against the union of the two landings' recorded
    claims — the baseline's versions at the merge base, at
    HEAD, and at the incoming ref — so a sibling landing that
    moved the same baseline is an ordinary event, not a
    conflict to resolve by hand. Growth beyond every claim
    is refused under the same never-up discipline.

    With `change_base` naming a git ref, the judgement is a
    change judgement instead (issue #873): the change is
    judged against the baseline as it stands at that ref —
    the base's baselines — with the working file read only
    as claims (an upward claim applies where its raise
    records chain from the base value to the claimed value).
    New and grown debt against that anchor fails, as the
    change's own; stale is reported and never taxed, because
    it banks at landing, where the baseline is re-derived
    from the landed tree. The change form joins no save, no
    --baseline-base and no disabled baseline, and the flat
    sweep carries no baseline for it to anchor on."""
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
        if change_base is not None:
            return Found(
                lines=[
                    "--change-base judges a change against the "
                    "base's size baseline, and the flat sweep "
                    "carries no baseline — the ratchet stands "
                    "only under the prove ruleset's tiers. "
                    "Declare tiers, or drop --change-base. "
                    "Nothing was judged."
                ],
                status="FAIL",
                fields={
                    "error": "change-base-without-tiers",
                    "change_base": change_base,
                    "files": len(files),
                },
            )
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
        match = _doc_tier(tiers, rel, root)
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
    # The component tier's totals (issue #748): each declared
    # component's docs summed whole, from the same rows the
    # tiers judged — a doc in several components counts toward
    # each, as components are independent totals.
    component_totals: dict[str, int] = {}
    component_members: dict[str, list[str]] = {}
    for name, patterns in components:
        matched = [
            (size, rel)
            for size, rel in rows
            if any(fnmatch.fnmatchcase(rel, pattern) for pattern in patterns)
        ]
        component_totals[name] = sum(size for size, _rel_path in matched)
        component_members[name] = [rel for _size, rel in matched]
        lines.append(
            f"COMPONENT\t{component_totals[name]}\t{name} "
            f"({len(matched)} doc(s))"
        )
    if components:
        fields["components"] = len(component_totals)
    over_map = {rel: size for size, rel, _tier_name, _budget in over_rows}
    measured = {rel: size for size, rel in rows}
    if change_base is not None:
        if save_baseline:
            return Found(
                lines=lines + [
                    "--change-base judges a change against the "
                    "base's baseline; --save-baseline writes this "
                    "tree's baseline. The two do not join: the "
                    "save is a banking act, the change judgement "
                    "banks nothing. Drop one of the two. Nothing "
                    "was judged or written."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-with-save",
                    "change_base": change_base,
                },
            )
        if baseline_base is not None:
            return Found(
                lines=lines + [
                    "--change-base anchors the judgement on the "
                    "base's baseline and reads this tree's file "
                    "as claims; --baseline-base judges this "
                    "tree's file against a ref. The two anchors "
                    "do not join. Drop one of the two. Nothing "
                    "was judged."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-with-baseline-base",
                    "change_base": change_base,
                },
            )
        if baseline is not None and not baseline:
            return Found(
                lines=lines + [
                    "--change-base judges the change against "
                    "the baseline at the base ref, but the "
                    "baseline is disabled here (--baseline \"\"), "
                    "so there is no baseline judgement for it to "
                    "anchor. Drop one of the two. Nothing was "
                    "judged."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-without-baseline",
                    "change_base": change_base,
                },
            )
    if save_baseline:
        defect: list[str] = []
        if landing_with is not None:
            claims, problem = landing_claims(
                root, save_baseline, landing_with
            )
            if problem:
                return Found(
                    lines=lines + [problem],
                    status="FAIL",
                    fields={
                        **fields,
                        "error": "landing-claims-unreadable",
                        "baseline": save_baseline,
                        "landing_with": landing_with,
                    },
                )
            refused, defect = _write_size_baseline_at_landing(
                root, save_baseline, over_map, claims,
                allowance=allow_raise,
                components=component_totals,
                measured=measured,
                component_members=component_members,
            )
        else:
            refused = _write_size_baseline(
                root, save_baseline, over_map,
                allowance=allow_raise,
                components=component_totals,
                measured=measured,
            )
        if defect:
            return Found(
                lines=lines + defect + ["Nothing was written."],
                status="FAIL",
                fields={
                    **fields,
                    "error": "landing-derivation-not-idempotent",
                    "baseline": save_baseline,
                    "landing_with": landing_with,
                },
            )
        if refused:
            return Found(
                lines=lines + refused + ["Nothing was written."],
                status="FAIL",
                fields={
                    **fields,
                    "error": "baseline-raise-refused",
                    "baseline": save_baseline,
                },
            )
        # The written baseline's own count of size entries,
        # as in file-cap (issue #924).
        written_sizes, _w_comps, _w_problem = _load_size_baseline(
            root, save_baseline
        )
        written = len(written_sizes or {})
        if landing_with is not None:
            lines.append(
                f"baseline: re-derived at landing with "
                f"{landing_with} — wrote {written} standing "
                f"doc(s) to {save_baseline} from the "
                "merged tree's measurements, judged against the "
                "two landings' recorded claims, and verified "
                "idempotent before writing"
                + (
                    f"; {len(component_totals)} component "
                    "total(s) banked with them"
                    if component_totals
                    else ""
                )
            )
            return Found(
                lines=lines,
                status="PASS",
                fields={
                    **fields,
                    "baseline": save_baseline,
                    "baselined": written,
                    "landing_with": landing_with,
                },
            )
        lines.append(
            f"baseline: wrote {written} standing "
            f"doc(s) to {save_baseline}"
            + (
                f"; {len(component_totals)} component total(s) "
                "banked with them"
                if component_totals
                else ""
            )
        )
        return Found(
            lines=lines,
            status="PASS",
            fields={**fields, "baseline": save_baseline, "baselined": written},
        )
    baseline_rel = DOCS_BASELINE if baseline is None else baseline
    if baseline_base is not None and not baseline_rel:
        return Found(
            lines=[
                "--baseline-base judges the standing baseline "
                "against a git ref, but the baseline is disabled "
                "here (--baseline \"\"), so there is no baseline "
                "judgement for it to join. Drop one of the two. "
                "Nothing was judged."
            ],
            status="FAIL",
            fields={"error": "baseline-base-without-baseline"},
        )
    recorded = None
    recorded_components = None
    change_claim_problems: list[str] = []
    if change_base is not None:
        (
            _change_state,
            recorded,
            _change_dupes,
            recorded_components,
            change_claim_problems,
            change_problem,
        ) = change_baseline(root, baseline_rel, change_base, dupes=False)
        if change_problem:
            return Found(
                lines=lines + [change_problem],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-baseline-unreadable",
                    "baseline": baseline_rel,
                    "change_base": change_base,
                },
            )
    elif baseline_rel:
        recorded, recorded_components, problem = _load_size_baseline(
            root, baseline_rel
        )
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
    base_problems: list[str] = []
    if baseline_base is not None:
        base_problems = baseline_base_problems(
            root, baseline_rel, baseline_base
        )
    if recorded is None:
        bare_fields = dict(fields)
        if base_problems:
            bare_fields["baseline_base_problems"] = len(base_problems)
        if change_base is not None:
            bare_fields["change_base"] = change_base
        return Found(
            lines=lines + base_problems,
            status="FAIL" if (over_rows or base_problems) else "PASS",
            fields=bare_fields,
        )
    standing, new, grown, stale = _baseline_split(over_map, recorded, measured)
    if change_base is not None:
        lines += _change_baseline_lines(
            "docs-size", baseline_rel, change_base, recorded,
            standing, new, grown, stale, measured,
        )
    else:
        lines += _baseline_lines(
            "docs-size", baseline_rel, recorded, standing, new, grown, stale, measured
        )
    c_standing: dict[str, int] = {}
    c_new: dict[str, int] = {}
    c_grown: dict[str, int] = {}
    c_stale: dict[str, int] = {}
    if recorded_components or component_totals:
        c_standing, c_new, c_grown, c_stale = _baseline_split(
            component_totals, recorded_components or {}
        )
        if change_base is not None:
            lines += _change_component_baseline_lines(
                "docs-size",
                baseline_rel,
                change_base,
                recorded_components or {},
                c_standing,
                c_new,
                c_grown,
                c_stale,
                component_totals,
            )
        else:
            lines += _component_baseline_lines(
                "docs-size",
                baseline_rel,
                recorded_components or {},
                c_standing,
                c_new,
                c_grown,
                c_stale,
                component_totals,
            )
    lines += base_problems
    lines += change_claim_problems
    judged_fields = _baseline_fields(
        fields, baseline_rel, standing, new, grown, stale
    )
    if recorded_components or component_totals:
        judged_fields = _component_baseline_fields(
            judged_fields, c_standing, c_new, c_grown, c_stale
        )
    if base_problems:
        judged_fields["baseline_base_problems"] = len(base_problems)
    if change_base is not None:
        judged_fields["change_base"] = change_base
        if change_claim_problems:
            judged_fields["change_claim_problems"] = len(change_claim_problems)
    # In the change form stale is reported, never taxed (issue
    # #873): the shrink banks at landing, so only the change's
    # own debt — new, grown, and claims its records do not
    # cover — fails the run.
    failed = bool(
        new or grown or c_new or c_grown
        or base_problems or change_claim_problems
    )
    if change_base is None:
        failed = failed or bool(stale or c_stale)
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields=judged_fields,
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
