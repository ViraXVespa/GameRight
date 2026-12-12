"""The extract gate: one named extraction proposal, judged against
the demo's gated flow (design/grok-bot-extract.md).

The demo's extract work was never a code-moving command; it was a
gated job. The User named a cluster and an owner route, and the
flow refused to proceed until each gate stood: the duplication was
measured (not eyeballed), the pair was not one the curated
do-not-merge list keeps separate, and an existing owner would stay
under the ship floor with the moved code inside it. GameRight
carried the detection half (the dupes sweep and its allow gate)
but none of the gates around an actual extraction; this module is
those gates, as a read-only judge. It moves nothing: a PASS is a
ruling that the named extraction may proceed, and the moving is
still the cutter's own work (the split tooling, the code map, the
prove run the constitution prescribes).

The gates, in the order judged, each with the read that judges it:

1. Proposal shape — exactly one receiving owner is named: an
   existing file (`owner`) or a module to create (`new_module`),
   inside the tree. Both, neither, a missing owner, or an
   already-existing "new" module refuse before anything is swept.
2. Measured duplication — the cluster is named by the key the
   dupes sweep gives it, and the row must clear the same
   near-identical bar the dupes gate applies (every `run` row,
   plus any kind at or over the gate score). A key naming no row,
   or a row under the bar, refuses: look-alikes that fail the
   near-identical test are how unlike flows get merged.
   A gated row the allow file confesses is not refused — it is
   reported as what it is, a resolved duplicate (status INFO,
   the confession's why quoted): the confession is one of the
   extract job's two legitimate end states, not a failure.
3. Do-not-merge — the cluster's files must not span both files
   of a pair the tree's do-not-merge list keeps separate. A hit
   refuses, quoting the row's why; only a User override of that
   specific row opens the extraction.
4. The receiving owner's floor — the moved body (measured from
   the first copy's span, in bytes) landing in the owner must
   leave the owner under the floor. An owner that already holds
   a copy of the cluster does not grow: its own copy is the one
   that stays. A new module is judged on the moved body alone.
   The floor is the demo's ship floor (10,000 bytes); the caller
   (the prove bridge) passes its own cap as `limit`.

The flow's User gate is the command's shape: nothing here sweeps
or routes until a named cluster and a named owner are handed to
it, which is the demo's "do not start this flow unless the User
named extract" carried as an interface.
"""
from __future__ import annotations

from pathlib import Path

from . import dupes, dupes_gate
from .model import DataFileError, Report

# The demo's ship floor (BOT.md, SHIP_BYTES): a live script at or
# over this many bytes fails the script cap. The bridge passes
# gameright.godot.prove's SCRIPT_CAP_BYTES, which is this number.
SHIP_FLOOR = 10_000


def _span_bytes(root: Path, where: str) -> int:
    """The byte size of one copy: the lines its span names in its
    file, terminators included. Spans are the dupes rows' own
    (file, first line, last line), 1-based and inclusive."""
    f, a, b = dupes_gate._span(where)
    lines = (root / f).read_bytes().splitlines(keepends=True)
    return sum(len(line) for line in lines[a - 1 : b])


def _fail(lines: list[str], fields: dict) -> Report:
    return Report(checker="extract", status="FAIL", counts={}, rows=[], lines=lines, fields=fields)


def _inside(root: Path, rel: str) -> Path | None:
    """The path `rel` names under `root`, or None when it escapes
    the tree (the lint writers' refusal, applied to a read)."""
    p = (root / rel).resolve()
    try:
        p.relative_to(root.resolve())
    except ValueError:
        return None
    return p


def run(
    root: Path,
    *,
    key: str | None = None,
    owner: str | None = None,
    new_module: str | None = None,
    limit: int = SHIP_FLOOR,
    lang: str = "all",
    min_lines: int = dupes.DEFAULT_MIN_LINES,
    min_block: int = dupes.DEFAULT_MIN_BLOCK,
    min_run: int = dupes.DEFAULT_MIN_RUN,
    min_clone: int = dupes.DEFAULT_MIN_CLONE,
    gate_score: int = dupes.DEFAULT_GATE_SCORE,
    allow_rel: str = dupes_gate.DEFAULT_ALLOW,
    do_not_merge_rel: str = dupes_gate.DEFAULT_DO_NOT_MERGE,
    config: dupes.DupesConfig = dupes.DEFAULT_CONFIG,
) -> Report:
    """Judge one extraction proposal. See the module docstring for
    the gates and their order."""
    head = "extract key=%s owner=%s floor=%d gate_score=%d" % (
        key or "-",
        owner or new_module or "-",
        limit,
        gate_score,
    )
    if key is None:
        return Report(
            checker="extract",
            status="INFO",
            counts={},
            rows=[],
            lines=[
                head,
                "extract judges one named proposal at a time: name a cluster by the "
                "key `gameright prove dupes --gate` prints and one receiving owner. "
                "Nothing was judged.",
            ],
            fields={"error": "no-proposal"},
        )

    # Gate 1 — the proposal's shape, before any sweep.
    if owner and new_module:
        return _fail(
            [
                head,
                f"refused: both an owner ({owner}) and a new module ({new_module}) are "
                "named. An extraction routes a cluster to exactly one receiving owner; "
                "name one of them.",
            ],
            {"error": "two-owners", "key": key},
        )
    if not owner and not new_module:
        return _fail(
            [
                head,
                "refused: no receiving owner is named. The extract flow routes a "
                "cluster to one owner — an existing file, or a new module in its "
                "owner's stem folder. Name one; the flow does not choose for you.",
            ],
            {"error": "no-owner", "key": key},
        )
    owner_rel = owner or new_module
    owner_path = _inside(root, owner_rel)
    if owner_path is None:
        return _fail(
            [
                head,
                f"refused: {owner_rel} resolves outside the tree. The receiving "
                "owner must live in the tree the cluster was measured in.",
            ],
            {"error": "owner-outside-tree", "key": key, "owner": owner_rel},
        )
    if owner and not owner_path.is_file():
        return _fail(
            [
                head,
                f"refused: the owner {owner} is not a file in this tree. If it is "
                "to be created by the extraction, name it as the new module instead.",
            ],
            {"error": "owner-missing", "key": key, "owner": owner},
        )
    if new_module and owner_path.exists():
        return _fail(
            [
                head,
                f"refused: the new module {new_module} already exists. An existing "
                "file is an existing owner — name it as the owner, so its size "
                "counts against the floor.",
            ],
            {"error": "module-exists", "key": key, "owner": new_module},
        )

    # The measured sweep every remaining gate reads from.
    rows = dupes.find(root, lang, min_lines, min_block, min_run, min_clone, config)
    row = next((r for r in rows if r["key"] == key), None)
    lines = [head, f"dupes sweep: {len(rows)} row(s) measured (lang={lang})"]

    # Gate 2 — measured duplication, at the gate's near-identical bar.
    if row is None:
        return _fail(
            lines
            + [
                f"refused (gate: measured duplication): no dupes row carries key "
                f"{key}. Keys are read from the current tree — a key dies when its "
                "code changes — so re-measure with `gameright prove dupes --gate` "
                "and name a standing row's key."
            ],
            {"error": "unknown-key", "key": key, "rows": len(rows)},
        )
    try:
        allow = dupes_gate.load_allow(root, allow_rel)
        standing = dupes_gate.check(root, rows, gate_score, allow_rel)
    except DataFileError as e:
        return _fail(lines + [str(e)], {"error": "allow-unusable", "key": key})
    files = sorted({dupes_gate._span(w)[0] for w in row["where"]})
    base_fields = {
        "key": key,
        "kind": row["kind"],
        "score": row["score"],
        "copies": row["copies"],
        "files": len(files),
    }
    kept = next((r for r in standing["kept"] if r["key"] == key), None)
    if kept is not None:
        entry = next((a for a in allow if a["key"] == key), {})
        why = str(entry.get("why", "")).strip()
        return Report(
            checker="extract",
            status="INFO",
            counts={"copies": row["copies"]},
            rows=[row],
            lines=lines
            + [
                f"cluster {row['kind']} score={row['score']} copies={row['copies']}: "
                + " | ".join(row["where"]),
                f"stands confessed: the dupes allow file ({allow_rel}) lists this "
                f"key with why: {why or '(no why recorded)'}",
                "a confessed duplicate is a resolved duplicate — no extraction is "
                "owed. If the pair should be extracted after all, retire the "
                "confession in the allow file first, so the record says one thing.",
            ],
            fields={**base_fields, "confessed": 1, "owner": owner_rel},
        )

    if row not in standing["gated"]:
        return _fail(
            lines
            + [
                f"refused (gate: measured duplication): this cluster is measured "
                f"({row['kind']}, score={row['score']}) but stands under the "
                f"near-identical bar — the dupes gate gates every run row and any "
                f"other kind at score {gate_score} or over. Extracting look-alikes "
                "that fail the near-identical test merges flows that only "
                "resemble each other."
            ],
            {**base_fields, "error": "below-bar", "gate_score": gate_score},
        )
    lines.append(
        f"gate measured duplication: {row['kind']} score={row['score']} "
        f"copies={row['copies']} clears the bar (gate score {gate_score}); "
        "no allow entry confesses this key"
    )

    # Gate 3 — the do-not-merge list.
    try:
        entries = dupes_gate.load_do_not_merge(root, do_not_merge_rel)
    except DataFileError as e:
        return _fail(lines + [str(e)], {**base_fields, "error": "do-not-merge-unusable"})
    hit = dupes_gate.do_not_merge_hit(entries, files)
    if hit is not None:
        pair = " and ".join(hit["files"])
        return _fail(
            lines
            + [
                f"refused (gate: do-not-merge): this cluster spans {pair}, a pair "
                f"the do-not-merge list ({do_not_merge_rel}) keeps separate — "
                f"why: {hit['why']}",
                "only a User override of that specific row opens this extraction; "
                "the flow does not argue with the list.",
            ],
            {**base_fields, "error": "do-not-merge", "pair": pair},
        )
    lines.append(
        f"gate do-not-merge: no listed pair spans this cluster's files "
        f"({len(entries)} row(s) in {do_not_merge_rel})"
    )

    # Gate 4 — the receiving owner stays under the floor.
    moved = _span_bytes(root, row["where"][0])
    owner_bytes = owner_path.stat().st_size if owner else 0
    holds_a_copy = owner is not None and owner_rel in files
    after = owner_bytes if holds_a_copy else owner_bytes + moved
    span = dupes_gate._span(row["where"][0])
    if after >= limit:
        return _fail(
            lines
            + [
                f"refused (gate: owner floor): {owner_rel} stands at {owner_bytes} "
                f"bytes; the moved body measures {moved} bytes (first copy, "
                f"{span[0]}:{span[1]}-{span[2]}); landing leaves it at {after} "
                f"bytes against the floor of {limit}. An existing owner must stay "
                "under the floor with the moved code inside it — split the owner "
                "first (a size job), or name a different owner."
            ],
            {
                **base_fields,
                "error": "owner-over-floor",
                "owner": owner_rel,
                "owner_bytes": owner_bytes,
                "moved_bytes": moved,
                "after_bytes": after,
                "limit": limit,
            },
        )
    if owner is None:
        lines.append(
            f"gate owner floor: the new module {owner_rel} is born holding the "
            f"moved body, {moved} bytes (first copy, {span[0]}:{span[1]}-{span[2]}), "
            f"under the floor of {limit}"
        )
    elif holds_a_copy:
        lines.append(
            f"gate owner floor: {owner_rel} already holds a copy of this cluster, "
            f"so it does not grow: it stands at {owner_bytes} bytes, under the "
            f"floor of {limit}; the other copies are what move"
        )
    else:
        lines.append(
            f"gate owner floor: {owner_rel} stands at {owner_bytes} bytes; the "
            f"moved body measures {moved} bytes (first copy, "
            f"{span[0]}:{span[1]}-{span[2]}); landing leaves it at {after} bytes, "
            f"under the floor of {limit}"
        )
    others = [f for f in files if f != owner_rel]
    lines.append(
        f"next: route the call sites to {owner_rel}"
        + (f"; the copies in {', '.join(others)} become calls" if others else "")
        + ". This gate moves nothing — prove the change after (the prove "
        "umbrella, this tree's ruleset, the code map if a new public helper "
        "path appears)."
    )
    return Report(
        checker="extract",
        status="PASS",
        counts={"copies": row["copies"]},
        rows=[row],
        lines=lines,
        fields={
            **base_fields,
            "owner": owner_rel,
            "owner_bytes": owner_bytes,
            "moved_bytes": moved,
            "after_bytes": after,
            "limit": limit,
        },
    )

