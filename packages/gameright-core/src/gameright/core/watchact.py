"""watchact — the watcher's hands: the reconciliation
act the green-unmergeable transition triggers.

The Author's amendment (2026-12-14): "we should
probably have this system autocorrect/reconcile and
only flag when valid issues." The named transition is
not a flag for a human — it is the trigger for the
system to reconcile the PR itself:

- merge the base branch in;
- re-derive the baselines at landing, through #661's
  landed derivation: each baseline's owning check
  re-saves it over the merged tree with
  ``--landing-with`` naming the incoming side, so the
  recomputation is judged against the union of the two
  landings' recorded claims;
- resolve a conflict on the registry surfaces
  (``generated/catalog.md``, ``generated/mcp_tools.json``)
  by regenerating them from the merged tree's own code,
  through the same tree-code regeneration the auto-render
  runs on the landed tree (issue #732): a derived conflict
  contains no disagreement to adjudicate — the
  regeneration is the resolution, and the surfaces are
  never a content-conflict flag;
- correct the changelog label at landing, through
  #655's landed landing step: the corrections are read
  from the landing step's own plan (``changelogland``),
  anchored at the base ref (#564) — the plan the
  landing loop itself will judge by;
- reconcile the code map at landing, when the merge
  conflicts on it (issue #734): the two sides' rows are
  unioned where their text outside the ticks agrees,
  and the map's own sync re-derives the ticks over the
  merged tree — what the sync leaves standing is named
  on the record, and a union the rows' prose cannot
  support is a content conflict, flagged like any
  other;
- re-emit the shot protocol artifact at landing (issue
  #737): the godot-shot package's generated artifact is
  derived content, so a merge conflict on it is taken
  by neither side — the artifact is re-emitted over
  the merged tree by the tree's own generator (a
  subprocess with the tree's source dirs on PYTHONPATH,
  the invocation CI itself uses: the installed gameright
  renders its own protocol, never the tree's), emitted
  twice and verified idempotent, then checked clean by
  the tree's own check. A refusal — the merged tree's
  generator cannot emit, or the emission cannot settle
  — is flagged like any other valid issue;
- union a conflict on the benchmark rows files
  (``state/benchmarks/results/*.jsonl``) mechanically (issue
  #739): the rows files are append-only — every recorder
  add appends rows after the standing ones — so a
  conflict where both sides only appended over the base
  unions without a judgement: the base's rows, then ours'
  appended rows, then theirs' appended rows not already
  standing (a row both batches recorded stands once).
  A side that rewrote a standing row is not an append,
  and the conflict is a content conflict like any other;
- regenerate the generated CI workflows at landing
  (issue #738): the workflows (the checks workflow and
  the auto-render workflow beside it) are derived from
  the checks the tree carries by the setup ci
  generator, so a merge conflict on one is taken by
  neither side, and the pair is regenerated over the
  merged tree on every act by the tree's own generator
  — a check-set change carries the generator's inputs,
  never its output, and no landing ever adjudicates a
  workflow. A refusal — the merged tree's generator
  cannot regenerate the pair, or the regeneration does
  not verify clean — is flagged like any other valid
  issue;
- assemble the growth ledger's records at landing
  (issue #760), where the repo declares a ledger
  (``design/baseline-growth.json``): the ledger is
  append-only, so a conflict on it with both sides
  standing is taken by the union of the two sides'
  records, standing history untouched; and after the
  re-derivation, on every act, the machinery assembles
  the record for every upward baseline move the landing
  carries that no standing record names — the derived
  half (baseline, path, from, to) read off the merge
  base the landing was taken at and the landed tree,
  the authored half (reason, issue) off the raise
  records standing on the landed entries — so no
  landing ever hand-appends to the shared tail, and
  two landings never collide on it. A move whose entry
  carries no covering record, or a standing record the
  adjudication refuses, flags baseline-beyond-growth
  and pushes nothing: the pawl's verdicts, kept as
  properties of the assembled record. A repo carrying
  no ledger owes nothing — the seam states its
  absence as no work;
- push, and let CI re-settle on the reconciled head;
- record the act on the PR, with its evidence.

The routine main-moved case never reaches a human. A
flag fires only for a valid issue: a content conflict
the merge cannot take cleanly, checks red on the
reconciled tree (judged in ``watchverdict``, where the
settle is seen), a baseline recomputation beyond
measured growth (the owning save's refusal, carried
verbatim), or the reconciliation failing repeatedly
on the same PR. Every seam (git, re-derivation, label
correction, the PR record) is a parameter, so the act
is fixture-testable end to end over local git trees
with no live GitHub — #616's testing shape, extended
to the act the amendment adds.

This module also carries the label-staleness read
(issue #669): ``watch label-check`` reads a waiting
PR's claimed changelog labels against the live chain
— through the same landing plan the act corrects by —
and fires the named "entry label stale" transition
into the sink. The read is the trigger and the whole
of the watcher's part: the correction stays the
landing step's and the act's.

The act also serves the generated-stale transition
(issue #1846): a settled-red PR failing only the
generated-surfaces check, with the base moved under
its head. The same hands serve it, on a clean or a
conflicting PR, with three differences the transition
carries: the registry surfaces are regenerated over
the merged tree on every such act, not only when the
merge conflicted on them — a clean merge can compose
a catalog that stands stale against the merged
sources; the composed tree is read by the verify
read (``setup verify``) before anything pushes, and
a tree that still stands stale pushes nothing and
flags what the read names; and the record names the
transition and the landing that caused it — the base
head the merge brought in, against the merge-base
the head stood at.

The act also serves the waiting-conflicted
transition (issue #1576): a PR still waiting on its
checks — no verdict stands fired for its head —
standing conflicting. The same hands serve it in the
generated form's course (regeneration on every act,
the verify read before the push), since its conflict
classes are the same family; a content conflict the
merge cannot take cleanly flags to the holder
through the act, so the holder is woken with the
conflict named either way. The record names the
transition and the landing that caused it, as the
generated form's does.

The act also serves the stale-course transition
(issue #1929): a settled-red PR whose failing checks
a speciation read named as the staleness class alone
— the baselines refusals and forked chains, stale
generated surfaces, the catalogs class, the moved
ratchets, across however many checks carry them. The
same hands serve it in the generated form's course,
with one leg the other forms do not carry: before
anything pushes, the composed tree re-proves the
failing checks' local forms (the ``reprove`` seam —
the prove triage over the landing range, and the
board-named failing tests re-run), because the
board's speciation reads lines, and lines can wear a
staleness tell over a defect. A re-proof that
speciates a real defect, or a failure no species
names, flags course-defect and pushes nothing: the
course's push stands only on a wholly clean
re-proof. The record names the transition, each
failing check with the species its lines carried,
and the re-proof's verdict.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

from . import (
    changelog,
    changelogland,
    changelogpool,
    generate,
    platformfact,
    watch,
    watchverdict,
)
from .found import git_stand_down, github_stand_down, read_only_stand_down
from .doclayout import tree_path

# The baselines the landing re-derivation recomputes,
# by the check that owns each one's save (#661's set:
# the files the prove checks bank).
BASELINE_CHECKS = {
    "docs-baseline.json": "docs-size",
    "file-cap-baseline.json": "file-cap",
    "script-cap-baseline.json": "script-cap",
}

# The registry surfaces (issue #732): derived from the
# command registry by gameright.core.generate. A conflict
# on one is resolved by regeneration from the merged
# tree, never adjudicated and never flagged — derived
# content carries no decisions (issue #731).
REGISTRY_SURFACES = {
    "generated/" + generate.MCP_FILE,
    "generated/" + generate.CATALOG_FILE,
}
ENTRY_PREFIX = changelog.UNRELEASED_REL + "/"
CODE_MAP_REL = "design/code-map.md"
# The shot protocol artifact (issue #737): the godot-shot
# package's generated file, at its package-carried path.
# A checkout that does not carry it re-emits nothing —
# the seam states its absence as no work, the same
# shape as a tree with no code map.
# The benchmark results (issue #739): the rows files the
# tree's recorders append to, under the one directory
# every recorder reads and writes.
BENCHMARK_RESULTS_REL = "state/benchmarks/results"
# The growth ledger (issue #760): the append-only
# record of every upward baseline move, at its
# design-carried path. A checkout that does not carry
# it owes nothing — the mechanism serves repos that
# declare one.
LEDGER_REL = "design/baseline-growth.json"
# The generated CI workflow (issue #738): the file the
# setup ci generator writes, at its workflow-carried path
# (cisetup's WORKFLOW_REL). A checkout that carries it
# not regenerates nothing — the seam states its absence
# as no work. (The autorender workflow stood beside it
# until its authoring role retired, issue #1308; the
# regeneration no longer produces or reads it.)
CI_WORKFLOW_RELS = {
    ".github/workflows/gameright.yml",
}
SHOT_ARTIFACT_REL = (
    "packages/gameright-godot-shot/generated/shot_protocol.json"
)
SHOT_SRC_RELS = (
    "packages/gameright-godot-shot/src",
    "packages/gameright-core/src",
)
RECONCILED = "reconciled"
RECONCILED_TITLE = "reconciled: base merged in"
CORRECTION_COMMIT = (
    "watch: reconciliation corrections — baselines "
    "re-derived at landing, changelog label corrected"
)
MAP_COMMIT = (
    "watch: reconciliation corrections — code map "
    "re-synced at landing"
)


def _is_baseline(path: str) -> bool:
    return path.startswith("design/") and path.rsplit("/", 1)[-1] in BASELINE_CHECKS


def _is_registry_surface(path: str) -> bool:
    return path in REGISTRY_SURFACES


def _is_code_map(path: str) -> bool:
    return path == CODE_MAP_REL


def _is_shot_artifact(path: str) -> bool:
    return path == SHOT_ARTIFACT_REL


def _is_benchmark_rows(path: str) -> bool:
    """A benchmark rows file (issue #739): one of the
    append-only .jsonl files the recorders add rows to."""
    return path.startswith(BENCHMARK_RESULTS_REL + "/") and path.endswith(".jsonl")


def _is_growth_ledger(path: str) -> bool:
    return path == LEDGER_REL


def _is_ci_workflow(path: str) -> bool:
    return path in CI_WORKFLOW_RELS


def _is_entry(path: str) -> bool:
    return path.startswith(ENTRY_PREFIX) and path.endswith(".md")


class Git:
    """The act's git hands, over one checkout of the
    PR's branch. Every method is a thin subprocess
    call; tests drive the real thing over local trees
    (a local bare remote stands in for the host)."""

    def __init__(self, checkout) -> None:
        self.root = Path(checkout).expanduser()

    def _run(self, *args: str) -> tuple[int, str, str]:
        proc = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout, proc.stderr

    def rev_parse(self, ref: str) -> str:
        rc, out, _ = self._run("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        return out.strip() if rc == 0 else ""

    def fetch(self) -> bool:
        rc, _, _ = self._run("fetch", "origin")
        return rc == 0

    def checkout(self, ref: str) -> bool:
        rc, _, _ = self._run("checkout", ref)
        return rc == 0

    def current_branch(self) -> str:
        rc, out, _ = self._run("rev-parse", "--abbrev-ref", "HEAD")
        return out.strip() if rc == 0 else ""

    def dirty(self) -> bool:
        _, out, _ = self._run("status", "--porcelain")
        return bool(out.strip())

    def diff_names(self, a: str, b: str) -> list[str]:
        _, out, _ = self._run("diff", "--name-only", f"{a}...{b}")
        return [line for line in out.splitlines() if line]

    def diff_name_status(self, a: str, b: str) -> str:
        _, out, _ = self._run("diff", "--name-status", f"{a}...{b}")
        return out

    def merge(self, ref: str) -> tuple[bool, list[str]]:
        rc, _, _ = self._run("merge", "--no-edit", ref)
        if rc == 0:
            return True, []
        return False, sorted(self.conflicted())

    def merge_base(self, a: str, b: str) -> str:
        rc, out, _ = self._run("merge-base", a, b)
        return out.strip() if rc == 0 else ""

    def conflicted(self) -> dict[str, set[int]]:
        """Conflicted paths with the stages standing for
        each: {1 base, 2 ours, 3 theirs}; an add/add
        conflict stands as {2, 3} with no stage 1."""
        _, out, _ = self._run("ls-files", "-u")
        found: dict[str, set[int]] = {}
        for line in out.splitlines():
            meta, _, path = line.partition("\t")
            parts = meta.split()
            if len(parts) >= 3 and path:
                found.setdefault(path, set()).add(int(parts[2]))
        return found

    def stage_text(self, path: str, stage: int) -> str | None:
        rc, out, _ = self._run("show", f":{stage}:{path}")
        return out if rc == 0 else None

    def write(self, rel: str, text: str) -> None:
        target = self.root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def add(self, *paths: str) -> None:
        if paths:
            self._run("add", "--", *paths)

    def add_all(self) -> None:
        self._run("add", "-A")

    def remove_file(self, rel: str) -> None:
        target = self.root / rel
        if target.exists():
            target.unlink()
        self._run("add", "-A", "--", rel)

    def commit_no_edit(self) -> bool:
        rc, _, _ = self._run("commit", "--no-edit")
        return rc == 0

    def commit(self, message: str) -> bool:
        rc, _, _ = self._run("commit", "-m", message)
        return rc == 0

    def abort_merge(self) -> None:
        self._run("merge", "--abort")

    def push(self, ref: str) -> tuple[bool, str]:
        rc, _, err = self._run("push", "origin", ref)
        return rc == 0, err.strip()


def _union_baseline(ours: str, theirs: str) -> str | None:
    """The union of two banked baseline versions: every
    entry either side carries, at the larger banked
    size, with both sides' raise records — so the
    landing re-derivation starts from everything any
    landing measured, and a raise beyond that is the
    refusal #661 names. None when either side is not
    the baseline shape (a list of path/bytes entries):
    the merge then judges it a content conflict."""
    try:
        left, right = json.loads(ours), json.loads(theirs)
    except json.JSONDecodeError:
        return None
    if not isinstance(left, list) or not isinstance(right, list):
        return None
    merged: dict[str, dict] = {}
    for side in (left, right):
        for entry in side:
            if not isinstance(entry, dict) or "path" not in entry or "bytes" not in entry:
                return None
            standing = merged.get(entry["path"])
            if standing is None:
                merged[entry["path"]] = {
                    "path": entry["path"],
                    "bytes": entry["bytes"],
                    "raises": list(entry.get("raises") or []),
                }
                continue
            standing["bytes"] = max(standing["bytes"], entry["bytes"])
            seen = {(r.get("from"), r.get("to"), r.get("issue")) for r in standing["raises"]}
            for record in entry.get("raises") or []:
                key = (record.get("from"), record.get("to"), record.get("issue"))
                if key not in seen:
                    standing["raises"].append(record)
                    seen.add(key)
    rows = [merged[path] for path in sorted(merged)]
    return json.dumps(rows, indent=1) + "\n"


def _map_row(line: str) -> tuple[str, str] | None:
    """One code-map row line, read minimally (the map's
    own parser lives in gameright-doc, which core cannot
    import): (system, the row's text outside its ticks) —
    the authored prose the union judges by — or None for
    any other line (prose, the header, the separator)."""
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    cells = [cell.strip() for cell in stripped.strip("|").split("|")]
    if len(cells) < 2 or not cells[0] or cells[0].lower() == "system":
        return None
    if all(set(cell) <= set("-: ") for cell in cells):
        return None
    prose = "".join(
        part for i, part in enumerate(cells[1].split("`")) if i % 2 == 0
    )
    return cells[0], " ".join(prose.split())


def _union_map_text(ours: str, theirs: str) -> str | None:
    """The union of two conflicting code-map versions
    (issue #734): ours' text, with the rows only theirs
    carries appended after ours' last row — sound only
    when everything outside the ticks agrees: the
    non-row lines identical, and every shared row's
    prose outside its ticks the same on both sides. The
    ticks themselves are not judged here at all — the
    landing sync re-derives them over the merged tree,
    which is what makes the union safe. None when the
    authored text differs: the merge then judges it a
    content conflict, like any other prose collision."""
    def split(text: str):
        lines = text.split("\n")
        rows: dict[str, tuple[int, str]] = {}
        for i, line in enumerate(lines):
            row = _map_row(line)
            if row is not None:
                rows[row[0]] = (i, row[1])
        return lines, rows

    o_lines, o_rows = split(ours)
    t_lines, t_rows = split(theirs)
    o_rest = [line for i, line in enumerate(o_lines) if i not in {i for i, _ in o_rows.values()}]
    t_rest = [line for i, line in enumerate(t_lines) if i not in {i for i, _ in t_rows.values()}]
    if o_rest != t_rest:
        return None
    for system, (_i, prose) in t_rows.items():
        if system in o_rows and o_rows[system][1] != prose:
            return None
    extra = [t_lines[t_rows[system][0]] for system in t_rows if system not in o_rows]
    if not extra:
        return ours
    if not o_rows:
        return None
    last = max(i for i, _ in o_rows.values())
    return "\n".join(o_lines[: last + 1] + extra + o_lines[last + 1:])


def _union_rows_text(base: str | None, ours: str, theirs: str) -> str | None:
    """The append-only union of two conflicting versions
    of a benchmark rows file (issue #739): ours' lines,
    with theirs' appended lines standing after them —
    sound only when both sides are the base's lines plus
    lines appended after them, the shape every recorder's
    add produces. A row both sides appended (the same run
    recorded by two batches) stands once, at ours'
    position. None when either side rewrote a standing
    row — the file is then authored content in dispute,
    not an append-only union, and the merge judges it a
    content conflict. An add/add conflict has no base:
    the empty base, and the same rule."""
    base_lines = base.splitlines() if base else []
    ours_lines = ours.splitlines()
    theirs_lines = theirs.splitlines()
    if ours_lines[: len(base_lines)] != base_lines:
        return None
    if theirs_lines[: len(base_lines)] != base_lines:
        return None
    merged = list(ours_lines)
    seen = set(ours_lines)
    for line in theirs_lines[len(base_lines):]:
        if line not in seen:
            merged.append(line)
            seen.add(line)
    return "\n".join(merged) + "\n"


def _ledger_canon(record: dict) -> str:
    return json.dumps(record, sort_keys=True)


def _append_ledger_records_text(text: str, records: list[dict]) -> str | None:
    """Append records to a standing ledger's text (issue
    #760), in core's own hand — the append the prove
    side's assembly performs, which core cannot import:
    each new record is serialized on its own and
    inserted before the closing bracket, so the
    standing records' bytes are history and stand
    untouched. None when the text's tail is not the
    shape the append expects."""
    stripped = text.rstrip()
    try:
        if json.loads(text) == []:
            body = json.dumps(records, indent=2, ensure_ascii=False)
            return body + "\n"
    except json.JSONDecodeError:
        return None
    if not stripped.endswith("]"):
        return None
    head = stripped[: stripped.rfind("]")].rstrip()
    if not head.endswith("}"):
        return None
    chunks = []
    for record in records:
        rendered = json.dumps(record, indent=2, ensure_ascii=False)
        chunks.append(
            ",\n" + "\n".join("  " + line for line in rendered.splitlines())
        )
    return head + "".join(chunks) + "\n]\n"


def _union_ledger_text(ours: str, theirs: str) -> str | None:
    """The union of two conflicting growth-ledger
    versions (issue #760): ours' text standing verbatim,
    with the records only theirs carries appended after
    them — the ledger is append-only, so two landings'
    records never disagree, they accumulate. A record
    both sides carry stands once, at ours' position.
    None when either side is not a JSON list of records:
    the merge then judges it a content conflict, like
    any other authored shape in dispute."""
    try:
        left, right = json.loads(ours), json.loads(theirs)
    except json.JSONDecodeError:
        return None
    if not isinstance(left, list) or not isinstance(right, list):
        return None
    if not all(isinstance(r, dict) for r in left + right):
        return None
    remaining = Counter(_ledger_canon(r) for r in left)
    extra: list[dict] = []
    for record in right:
        canon = _ledger_canon(record)
        if remaining[canon] > 0:
            remaining[canon] -= 1
        else:
            extra.append(record)
    if not extra:
        return ours
    return _append_ledger_records_text(ours, extra)


def _landing_plan(git: Git, base_ref: str, branch_entries: list[str]):
    """The landing step's own plan for the branch's
    entries, read against the live chain at ``base_ref``
    — #655's landed machinery (``changelogland``),
    anchored at the base ref through the changelog
    family's own base-pool read (#564). Returns
    (plan, entries by name), or None when no plan
    stands: a pooled pool (its names cannot collide —
    #655's boundary) or an unreadable base or pool.
    Both the act's
    label corrections and the label-staleness read
    judge from this one plan, so the name the watcher
    reports stale is the name the landing step assigns,
    derived once, by the machinery that owns it. The
    labelled mode (#761) plans here too: its steps are
    assignments, the renames the act performs as the
    landing's own act for that shape."""
    if not branch_entries:
        return None
    mode, problem = changelogpool.read_mode(git.root / "changelog")
    if problem or mode not in ("sequential", "labelled"):
        return None
    _names, base_entries, base_text, problems = changelog._base_pool(
        git.root, base_ref
    )
    if problems:
        return None
    added_names = changelogland._added_entry_names(git.root, base_ref)
    if added_names is None:
        return None
    entries, problems = changelogpool.load_entries(
        git.root / changelog.UNRELEASED_REL, mode, require_kind=False
    )
    if problems:
        return None
    carried = {rel.rsplit("/", 1)[-1] for rel in branch_entries}
    by_name = {entry.name: entry for entry in entries}
    added = [
        by_name[name]
        for name in sorted(added_names)
        if name in by_name and name in carried
    ]
    base, _source = changelog.base_from(changelog.git_tags(git.root), base_text)
    plan = changelogland.plan_landing(base, base_entries, added, mode=mode)
    if plan.problems:
        return None
    return plan, by_name


def plan_label_corrections(git: Git, base_ref: str, branch_entries: list[str]) -> dict[str, str]:
    """#655's seam, re-pointed at the landed landing
    step: the corrections are the landing plan's own
    steps — for each changelog entry the branch
    carries, the name the plan gives it when it lands
    (an assignment for a versionless entry, a
    correction for a claimed label the chain has
    taken), read from ``changelogland.plan_landing``
    against the live chain anchored at the base ref
    (#564). Returns {old path: landing path}.
    Sequential and labelled repos: pooled mode derives
    one version for the whole pool, so no label can go
    stale (#655's boundary); in a labelled repo every
    step is an assignment (#761), the rename the act
    performs as that shape's landing act. The act's
    shape is unchanged; only the seam's composition
    moved, from a transitional per-entry re-derivation
    to the landing step's plan itself."""
    landed = _landing_plan(git, base_ref, branch_entries)
    if landed is None:
        return {}
    plan, _by_name = landed
    return {
        f"{changelog.UNRELEASED_REL}/{step.old_name}": (
            f"{changelog.UNRELEASED_REL}/{step.new_name}"
        )
        for step in plan.steps
    }


def label_staleness(git: Git, base_ref: str, branch_entries: list[str]) -> list[dict] | None:
    """The label-staleness read (issue #669): the
    branch's claimed labels the live chain has taken,
    judged from the same landing plan the act corrects
    by — a plan step of kind "correct" is a stale
    claim, stated as {name, claimed, assigned}.
    Versionless entries plan as assignments, never
    corrections: they claim nothing, so the chain can
    take nothing from them, and they never appear here.
    A labelled repo's entries plan as assignments too
    (#761): a provisional label is never stated
    stale, so the read stands empty there. None when no
    plan stands (a pooled pool, an unreadable chain) —
    the condition has nothing to fire on; an empty list
    when the plan stands and every claimed label still
    stands free."""
    landed = _landing_plan(git, base_ref, branch_entries)
    if landed is None:
        return None
    plan, by_name = landed
    stale = []
    for step in plan.steps:
        if step.kind != "correct":
            continue
        stale.append({
            "name": step.old_name,
            "claimed": str(by_name[step.old_name].label),
            "assigned": str(step.label),
        })
    return stale


def _refusal_tail(stdout: str, stderr: str = "") -> str:
    """A refused seam's reason, read whole (issue #1874):
    the last line of the child's stdout that states
    something — the RESULT line is the verdict, not the
    reason, so it never stands as the tail — else the
    last line of its stderr, which is where a refusal
    escaping as an exception leaves its words (an
    exception's own line is its traceback's last).
    "no output" only when neither stream carries a
    line: a flag that fires carries the refusal's
    reason, never a guess at it — a genuine conflict
    and a curable defect must not arrive wearing the
    same empty reason."""
    for stream in (stdout, stderr):
        lines = [
            line.strip()
            for line in stream.splitlines()
            if line.strip() and not line.startswith("RESULT ")
        ]
        if lines:
            return lines[-1]
    return "no output"


def default_rederive(checkout, landing_with: str | None = None) -> tuple[list[str], list[str], str | None]:
    """#661's seam, re-pointed at the landed landing
    derivation: run each baseline's owning check's own
    save over the merged tree, with ``--landing-with``
    naming the incoming side of the merge (the base
    ref the act merged in), so the recomputation is
    judged against the union of the two landings'
    recorded claims — a sibling landing that moved the
    same baseline is an ordinary event, not a refusal.
    Returns (re-derived, skipped, refusal): a save
    that refuses — a recomputation beyond every
    recorded claim — comes back as the refusal text,
    and the act flags it rather than pushing past it.
    Without an incoming ref the saves run plain, the
    shape the seam carried before the derivation
    landed."""
    root = Path(checkout).expanduser()
    derived: list[str] = []
    skipped: list[str] = []
    design = tree_path(root, 'design')
    if not design.is_dir():
        return derived, skipped, None
    cli = platformfact.sibling_program("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    # The baselines standing in this tree: the file form's
    # JSONs, and — the records form (issue #1747) — every
    # baseline whose decision records stand under
    # state/baseline-records/, its JSON an unversioned fold
    # that may not stand in the checkout at all. The save
    # for a records baseline appends its records and
    # materializes the fold, the same landing discipline in
    # the form the tree carries.
    standing = {path.name for path in design.glob("*-baseline.json")}
    records_root = tree_path(root, "state") / "baseline-records"
    if records_root.is_dir():
        for folder in records_root.iterdir():
            if folder.is_dir() and any(folder.glob("*.json")):
                standing.add(f"{folder.name}.json")
    for name in sorted(standing):
        path = design / name
        rel = f"design/{name}"
        check = BASELINE_CHECKS.get(name)
        if check is None:
            skipped.append(rel)
            continue
        command = [*program, "prove", check, "--save-baseline", rel]
        if landing_with:
            command += ["--landing-with", landing_with]
        proc = subprocess.run(
            command,
            cwd=root, capture_output=True, text=True,
        )
        if proc.returncode != 0 or "RESULT FAIL" in proc.stdout:
            tail = _refusal_tail(proc.stdout, proc.stderr)
            return derived, skipped, (
                f"the {check} baseline re-derivation at landing refused: {tail}"
            )
        derived.append(rel)
    return derived, skipped, None


def default_regenerate(checkout) -> tuple[list[str], str | None]:
    """#732's seam: regenerate the registry surfaces over
    the merged tree from the tree's own code, through
    generate.run_tree_generate — the same tree-code
    regeneration the auto-render runs on the landed tree,
    verification included. Returns (regenerated, refusal):
    a regeneration the tree's generator refuses or whose
    verification fails comes back as the refusal text, and
    the act flags the conflict rather than pushing past
    it — a derived conflict the regeneration cannot take
    is a valid issue, named in the flag."""
    ok, lines = generate.run_tree_generate(Path(checkout).expanduser())
    if not ok:
        tail = _refusal_tail("\n".join(lines))
        return [], (
            "the registry regeneration at landing refused: " + tail
        )
    return sorted(REGISTRY_SURFACES), None


def default_verify(checkout) -> tuple[bool, list[str], str | None]:
    """The generated-stale act's final read (issue
    #1846): judge the composed tree with the verify
    read itself — ``gameright setup verify`` over the
    checkout, the same read the generated-surfaces CI
    job runs in its whole-tree form — through the same
    sibling dispatch the other seams use. Returns
    (clean, stale, refusal): the surface keys the read
    names stale, and a refusal when the read itself
    cannot run or fails without naming a surface —
    the act flags either rather than pushing past a
    read it could not take."""
    root = Path(checkout).expanduser()
    cli = platformfact.sibling_program("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    proc = subprocess.run(
        [*program, "setup", "verify", "--root", str(root)],
        cwd=root, capture_output=True, text=True,
    )
    stale: list[str] = []
    for line in proc.stdout.splitlines():
        if line.startswith("stale: the ") and " surface" in line:
            key = line[len("stale: the "):].split(" surface", 1)[0].strip()
            if key and key not in stale:
                stale.append(key)
    if proc.returncode == 0 and "RESULT FAIL" not in proc.stdout:
        return True, [], None
    if stale:
        return False, stale, None
    tail = _refusal_tail(proc.stdout, proc.stderr)
    return False, [], f"the verify read over the composed tree refused: {tail}"


def default_reprove(checkout, base_ref: str, failing: list) -> tuple[bool, list[str]]:
    """The stale-course act's re-proof (issue #1929):
    judge the composed tree by the failing checks'
    local forms, through the same sibling dispatch the
    other seams use. Two legs, each scoped to the
    board's failing set:

    - the prove leg: ``gameright prove triage`` over
      the landing range (``base_ref...HEAD``) — the
      standing speciation run the way the failure
      arrived. Its verdict judges: a PASS leaves
      nothing standing; a speciation carrying a real
      defect or an indeterminate entry names the
      course's stop; a staleness species still standing
      after the course's own remedies names it too —
      the hands did not cure what they were served.
    - the tests leg: every board-named failing test
      (carried on the speciation read) re-run by name
      in its suite's directory, its output read by
      the suite runner's own failure-block parser. A
      test that passes on the composed tree had the
      staleness for its ground; one that still fails
      names the stop with its own exception line.

    The ``generated`` check's local form is the verify
    read, which the act runs beside this seam, so it
    is not re-run here. Returns (clean, problems):
    every standing problem, in the lines that named
    it."""
    root = Path(checkout).expanduser()
    problems: list[str] = []
    cli = platformfact.sibling_program("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    tests = [
        test
        for row in failing
        for test in (row.get("tests") or [])
    ]
    prove_leg = any(
        (row.get("name") or "") != watchverdict.GENERATED_CHECK_NAME
        and not (row.get("tests") or [])
        for row in failing
    )
    if prove_leg:
        proc = subprocess.run(
            [*program, "prove", "triage", "--root", str(root),
             "--range", f"{base_ref}...HEAD"],
            cwd=root, capture_output=True, text=True,
        )
        if proc.returncode != 0 or "RESULT FAIL" in proc.stdout:
            entries = [
                line.strip() for line in proc.stdout.splitlines()
                if line.strip().startswith("- check ")
                or line.strip().startswith("- case ")
            ]
            if entries:
                problems.extend(
                    f"the re-proof's triage speciated: {entry}"
                    for entry in entries
                )
            else:
                problems.append(
                    "the re-proof's triage refused: "
                    + _refusal_tail(proc.stdout, proc.stderr)
                )
    for dotted in tests:
        parts = dotted.split(".")
        target = parts[0] + ".py"
        suite_dir = None
        for candidate in sorted(root.glob("packages/*/tests")):
            if (candidate / target).is_file():
                suite_dir = candidate
                break
        if suite_dir is None:
            problems.append(
                f"the re-proof found no suite carrying {target} "
                f"for the board-named failing test {dotted}"
            )
            continue
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", dotted],
            cwd=suite_dir, capture_output=True, text=True,
        )
        if proc.returncode != 0:
            from . import suiterun

            blocks = suiterun.parse_failure_blocks(
                proc.stdout + proc.stderr
            )
            if blocks:
                problems.extend(
                    f"the board-named failing test still fails on "
                    f"the composed tree: {kind}: {test} — {exc}"
                    for kind, test, exc in blocks
                )
            else:
                problems.append(
                    f"the board-named failing test {dotted} still "
                    "fails on the composed tree: "
                    + _refusal_tail(proc.stdout, proc.stderr)
                )
    return not problems, problems


def default_sync_map(checkout) -> tuple[int, str | None]:
    """#734's seam: run the code map's own landing sync
    (``gameright doc code-map sync``) over the merged
    tree, the same dispatch default_rederive uses for
    the baseline saves. Returns (standing, refusal):
    the count of items the sync left standing for a
    decision (named on the act's record), and a refusal
    when the sync itself fails — the act flags it
    rather than pushing past it. A tree with no map
    reconciles trivially: (0, None), no dispatch."""
    root = Path(checkout).expanduser()
    if not (tree_path(root, CODE_MAP_REL)).is_file():
        return 0, None
    cli = platformfact.sibling_program("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    proc = subprocess.run(
        [*program, "doc", "code-map", "sync", "--root", str(root)],
        cwd=root, capture_output=True, text=True,
    )
    if proc.returncode != 0 or "RESULT FAIL" in proc.stdout:
        tail = _refusal_tail(proc.stdout, proc.stderr)
        return 0, f"the code-map sync at landing refused: {tail}"
    standing = 0
    for line in proc.stdout.splitlines():
        if line.startswith("RESULT"):
            for token in line.split():
                if token.startswith("standing="):
                    try:
                        standing = int(token.split("=", 1)[1])
                    except ValueError:
                        standing = 0
    return standing, None

def default_reemit_shot(checkout) -> tuple[bool, str | None]:
    """#737's seam: re-emit the shot protocol artifact
    over the merged tree, through the tree's OWN
    generator — a subprocess running the checkout's
    protocolgen with the tree's source dirs on
    PYTHONPATH, the invocation CI itself uses. The
    installed gameright that drives the act renders
    only its own protocol, so it must never emit this
    artifact into a tree. The emission runs twice and
    the second must change no byte (the regeneration
    verified idempotent on the landed tree), and the
    tree's own ``--check`` must then read the artifact
    clean — no defects, no notes. Returns (reemitted,
    refusal): a tree carrying no artifact re-emits
    nothing, trivially (False, None); a refusal names
    why the merged tree's generator could not settle
    the artifact, and the act flags it rather than
    pushing past it."""
    root = Path(checkout).expanduser()
    artifact = root / SHOT_ARTIFACT_REL
    if not artifact.is_file():
        return False, None
    env = dict(os.environ)
    pythonpath = [str(root / rel) for rel in SHOT_SRC_RELS]
    if env.get("PYTHONPATH"):
        pythonpath.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(pythonpath)
    module = [sys.executable, "-m", "gameright.godot_shot.protocolgen"]

    def run(*args: str) -> tuple[int, str, str]:
        proc = subprocess.run(
            [*module, *args],
            cwd=root, env=env, capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout, proc.stderr

    def tail(out: str, err: str = "") -> str:
        return _refusal_tail(out, err)

    code, out, err = run("--emit", str(artifact))
    if code != 0:
        return False, (
            "the shot protocol re-emission at landing refused: "
            f"the merged tree's generator failed to emit ({tail(out, err)})"
        )
    first = artifact.read_bytes()
    code, out, err = run("--emit", str(artifact))
    if code != 0:
        return False, (
            "the shot protocol re-emission at landing refused: "
            f"the merged tree's generator failed to re-emit ({tail(out, err)})"
        )
    if artifact.read_bytes() != first:
        return False, (
            "the shot protocol re-emission at landing refused: "
            "the emission is not idempotent over the merged tree — "
            "a second emission changed bytes the first had settled"
        )
    code, out, err = run("--check")
    if code != 0 or "RESULT PASS" not in out or "regeneration note" in out:
        return False, (
            "the shot protocol re-emission at landing refused: "
            "the tree's own check does not read the re-emitted "
            f"artifact clean ({tail(out, err)})"
        )
    return True, None


def default_regenerate_workflows(checkout) -> tuple[bool, str | None]:
    """#738's seam: regenerate the generated CI workflows
    over the merged tree, through the tree's OWN setup ci
    generator — the tree-code regeneration the verify
    read's dispatch runs, verification included (the
    standing files read back against a fresh generation).
    The installed gameright that drives the
    act never generates a tree's workflows from the
    landed tree's declarations with its own generator
    where the tree carries the generator's source: the
    workflows are the landed tree's generator's output,
    or they are nothing. Returns (regenerated, refusal):
    a tree carrying no generated workflows regenerates
    nothing, trivially (False, None); a refusal names why
    the merged tree's generator could not settle the
    workflows, and the act flags it rather than pushing past
    it."""
    from . import cisetup

    root = Path(checkout).expanduser()
    if not any((root / rel).is_file() for rel in sorted(CI_WORKFLOW_RELS)):
        return False, None
    ok, lines = cisetup.run_tree_workflows(root)
    if not ok:
        tail = _refusal_tail("\n".join(lines))
        return False, (
            "the CI workflow regeneration at landing refused: " + tail
        )
    return True, None


def default_assemble_ledger(checkout, landing_base: str) -> tuple[list[str], str | None]:
    """#760's seam: assemble the growth ledger's records
    over the merged tree, through the prove side's own
    assembly — ``gameright prove baselines
    --assemble-ledger`` naming the merge base the
    landing was taken at, the same CLI dispatch
    default_rederive uses for the baseline saves (core
    never imports prove). Returns (appended, refusal):
    the descriptions of the records the assembly
    appended, and a refusal when the assembly refuses —
    a move whose entry carries no covering record, or
    a standing record the adjudication refuses — which
    the act flags rather than pushing past. A tree
    carrying no ledger assembles nothing, trivially
    ([], None), no dispatch: the mechanism serves
    repos that declare one."""
    root = Path(checkout).expanduser()
    if not (tree_path(root, LEDGER_REL)).is_file():
        return [], None
    cli = platformfact.sibling_program("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    proc = subprocess.run(
        [
            *program, "prove", "baselines",
            "--root", str(root),
            "--assemble-ledger", landing_base,
        ],
        cwd=root, capture_output=True, text=True,
    )
    appended = [
        line.removeprefix("growth ledger: appended ")
        for line in proc.stdout.splitlines()
        if line.startswith("growth ledger: appended ")
    ]
    if proc.returncode != 0 or "RESULT FAIL" in proc.stdout:
        problems = [
            line for line in proc.stdout.splitlines()
            if line.strip()
            and not line.startswith("growth ledger: the assembly")
            and not line.startswith("RESULT")
        ]
        tail = (
            "; ".join(problems)
            if problems
            else _refusal_tail(proc.stdout, proc.stderr)
        )
        return appended, (
            f"the growth ledger assembly at landing refused: {tail}"
        )
    return appended, None


def default_record(repo: str, pr: int, text: str) -> bool:
    """The act's record on the PR: one comment carrying
    the act and its evidence, the way a desk's acts
    stand on the record."""
    proc = subprocess.run(
        ["gh", "pr", "comment", str(pr), "--repo", repo, "--body", text],
        capture_output=True, text=True,
    )
    return proc.returncode == 0


def _flag_failure(state, entry, sha, flag, issue, events, now) -> dict:
    """Count a failed reconciliation and fire its flag:
    the flag names the valid issue, and the count is
    what a later trigger reads for the repetition."""
    watchverdict.note_reconcile_failure(state, entry["repo"], int(entry["pr"]), flag, now)
    record = watchverdict.flag_event(state, entry, sha, flag, issue, "reconcile-act", now)
    if record is not None:
        events.append(record)
    return {"acted": False, "reason": "flagged", "flag": flag}


def reconcile_act(state, entry, *, pr_read, checkout, git=None, rederive=None,
                  regenerate=None, correct_label=None, record=None,
                  now=None, sync_map=None,
                  reemit_shot=None,
                  regenerate_workflows=None,
                  assemble_ledger=None,
                  verify=None, reprove=None) -> tuple[list[dict], dict]:
    """Perform the reconciliation for one registered
    PR a named transition stands fired for: the
    green-unmergeable transition (a settled-green head
    standing conflicting), the generated-stale
    transition (a settled-red head failing only the
    generated-surfaces check, the base moved under it —
    served on a clean or a conflicting PR, with the
    registry regeneration on every act and the verify
    read over the composed tree before the push), the
    waiting-conflicted transition (issue #1576: a
    head no verdict stands fired for, standing
    conflicting — served in the generated form's course,
    regeneration on every act and the verify read
    before the push, since its conflict classes are
    the same family), or the stale-course transition
    (issue #1929: a settled-red head whose failing
    checks a speciation read named as the staleness
    class alone — served in the generated form's
    course, with the re-proof of the failing checks'
    local forms over the composed tree before the
    push). Returns (events, outcome): the events the
    act fires (the transition it completes, its own
    reconciled record, or a flag), and the outcome the
    command reports. The verdict core is never
    consulted and never touched — the act reads the
    mergeable fact and the fired ledger, nothing else."""
    repo, pr = entry["repo"], int(entry["pr"])
    pr_obj = pr_read.get("pull_request") if isinstance(pr_read, dict) else None
    if not isinstance(pr_obj, dict):
        pr_obj = pr_read if isinstance(pr_read, dict) else {}
    value = watchverdict.mergeable_from_pr(pr_obj)
    head = pr_obj.get("head") or {}
    sha = head.get("sha") or ""
    events: list[dict] = []
    if value == "conflicting":
        watchverdict.note_mergeable(state, repo, pr, value, sha)
        events.extend(watchverdict._unmergeable_transition(state, entry, sha, "reconcile-act", now))
        # The waiting-conflicted transition is not fired
        # here: the act serves a transition that stands
        # fired by a door (a mergeable delivery or the
        # reconcile read, which judge the head's waiting
        # from its check activity) — a bare PR read in
        # the act's hand is not that judgement, and an
        # act that created its own trigger would act on
        # PRs no door ever named.
    unmergeable = f"{repo}|{pr}|{sha}|{watchverdict.UNMERGEABLE}" in state["fired"]
    generated = f"{repo}|{pr}|{sha}|{watchverdict.GENERATED_STALE}" in state["fired"]
    waiting = f"{repo}|{pr}|{sha}|{watchverdict.WAITING_CONFLICTED}" in state["fired"]
    course = f"{repo}|{pr}|{sha}|{watchverdict.STALE_COURSE}" in state["fired"]
    if not unmergeable and not generated and not waiting and not course:
        if value != "conflicting":
            return events, {"acted": False, "reason": "not-conflicting", "mergeable": value}
        return events, {"acted": False, "reason": "not-triggered"}
    if waiting and not unmergeable and value == "unknown":
        # The waiting form's fact was conflicting when
        # it fired; an unreadable re-read judges nothing.
        # The act stands down without counting a failure
        # — the fact is transient by the host's own
        # computation, and the next evaluation reads it
        # again.
        return events, {"acted": False, "reason": "mergeable-unknown", "mergeable": value}
    if (unmergeable or waiting) and value != "conflicting":
        # The conflict-keyed roads keep their live gate:
        # the act re-reads the mergeable fact, and a PR
        # no longer conflicting — reconciled already, by
        # this system or another hand — is a plain no-op.
        return events, {"acted": False, "reason": "not-conflicting", "mergeable": value}
    if not unmergeable and not waiting and value == "unknown":
        # The generated form serves a clean or a
        # conflicting PR, and the course form (issue
        # #1929) serves the same two standings; an
        # unreadable mergeable fact judges neither. The
        # act stands down without counting a failure —
        # the fact is transient by the host's own
        # computation, and the next evaluation reads it
        # again.
        return events, {"acted": False, "reason": "mergeable-unknown", "mergeable": value}
    generated_mode = generated and not unmergeable
    waiting_mode = waiting and not unmergeable and not generated
    course_mode = course and not unmergeable and not generated and not waiting
    verified_mode = generated_mode or waiting_mode or course_mode
    trigger = (
        watchverdict.UNMERGEABLE if unmergeable
        else watchverdict.GENERATED_STALE if generated
        else watchverdict.WAITING_CONFLICTED if waiting
        else watchverdict.STALE_COURSE
    )
    failures = watchverdict.reconcile_failure_count(state, repo, pr)
    if failures >= watchverdict.MAX_RECONCILE_FAILURES:
        last = (state.get("reconcile_failures") or {}).get(f"{repo}|{pr}", {})
        record = watchverdict.flag_event(
            state, entry, sha, watchverdict.FLAG_REPEATED_FAILURE,
            f"the reconciliation has failed {failures} times on this PR "
            f"(last: {last.get('last_flag') or 'the act itself'}); "
            "it is not retried automatically",
            "reconcile-act", now,
        )
        if record is not None:
            events.append(record)
        return events, {"acted": False, "reason": "flagged", "flag": watchverdict.FLAG_REPEATED_FAILURE}

    git = git if git is not None else Git(checkout)
    regenerate = regenerate if regenerate is not None else default_regenerate
    correct_label = correct_label if correct_label is not None else plan_label_corrections
    record = record if record is not None else default_record
    head_ref = head.get("ref") or entry.get("branch") or ""
    base_name = (pr_obj.get("base") or {}).get("ref") or "main"
    base_ref = f"origin/{base_name}"
    if rederive is None:
        # The default re-derivation is #661's landing
        # derivation, judged against the incoming side
        # the act is merging in — this base ref.
        rederive = lambda root: default_rederive(root, base_ref)  # noqa: E731
    if not head_ref or not git.fetch() or not git.checkout(head_ref):
        watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
        return events, {"acted": False, "reason": "checkout-failed"}
    pre = git.rev_parse("HEAD")
    if pre != sha:
        return events, {"acted": False, "reason": "head-moved", "head": pre}
    # The merge base the landing is taken at, read before
    # the merge moves anything: the growth ledger's
    # assembly reads its moves off this base and the
    # landed tree (issue #760).
    landing_base = git.merge_base(pre, base_ref) or pre

    if sync_map is None:
        sync_map = default_sync_map
    if reemit_shot is None:
        reemit_shot = default_reemit_shot
    if regenerate_workflows is None:
        regenerate_workflows = default_regenerate_workflows
    if assemble_ledger is None:
        assemble_ledger = lambda root: default_assemble_ledger(root, landing_base)  # noqa: E731
    if verify is None:
        verify = default_verify
    if reprove is None:
        reprove = default_reprove
    course_failing = (
        watchverdict.stale_course_for(state, repo, pr, sha) or []
        if course_mode else []
    )
    branch_entries = [p for p in git.diff_names(base_ref, "HEAD") if _is_entry(p)]
    corrections = correct_label(git, base_ref, branch_entries)
    applied: set[str] = set()
    regenerated_surfaces: list[str] = []
    registry_conflicted = False
    map_unioned = False
    map_standing = 0
    shot_conflicted = False
    rows_unioned: list[str] = []
    workflows_conflicted = False
    ledger_unioned = False
    merged, conflicts = git.merge(base_ref)
    if not merged:
        stages = git.conflicted()
        content = [
            path for path in conflicts
            if not _is_baseline(path)
            and not _is_registry_surface(path)
            and not (_is_entry(path) and stages.get(path) == {2, 3})
            # The map is taken by union whenever both sides'
            # versions stand (stages 2 and 3 — a modify/modify
            # carries stage 1 beside them, an add/add does not);
            # a delete against a modify leaves one side absent,
            # and that is a content conflict like any other.
            and not (_is_code_map(path) and stages.get(path, set()) >= {2, 3})
            # The shot artifact is taken by neither side when
            # both stand: it is derived content, and the
            # re-emission after the merge overwrites whichever
            # side clears the conflict with the merged tree's
            # fresh render. A delete against a modify is a
            # content conflict like any other.
            and not (_is_shot_artifact(path) and stages.get(path, set()) >= {2, 3})
            # The benchmark rows (issue #739) are taken
            # mechanically when both sides stand, by the
            # append-only union. A delete against a modify
            # leaves one side absent, and that is a content
            # conflict like any other.
            and not (_is_benchmark_rows(path) and stages.get(path, set()) >= {2, 3})
            # The generated CI workflows (issue #738) are
            # taken by neither side when both stand: they
            # are derived content, and the regeneration
            # after the merge overwrites whichever side
            # clears the conflict with the merged tree's
            # fresh generation. A delete against a modify
            # leaves one side absent, and that is a
            # content conflict like any other.
            and not (_is_ci_workflow(path) and stages.get(path, set()) >= {2, 3})
            # The growth ledger (issue #760) is taken by the
            # union of its records when both sides stand: it
            # is append-only, so the two landings' records
            # accumulate rather than disagree. A delete
            # against a modify leaves one side absent, and
            # that is a content conflict like any other.
            and not (_is_growth_ledger(path) and stages.get(path, set()) >= {2, 3})
        ]
        if content:
            git.abort_merge()
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                "a content conflict the merge cannot take cleanly: " + ", ".join(content),
                events, now,
            )
            return events, outcome
        registry_conflicts = [p for p in conflicts if _is_registry_surface(p)]
        for path in conflicts:
            if _is_registry_surface(path):
                # Resolved by the regeneration below, once the
                # rest of the merge stands: the regenerated
                # content replaces both sides wholesale.
                continue
            if _is_baseline(path):
                union = _union_baseline(
                    git.stage_text(path, 2) or "", git.stage_text(path, 3) or ""
                )
                if union is None:
                    git.abort_merge()
                    outcome = _flag_failure(
                        state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                        f"the baseline at {path} conflicted in a shape the "
                        "landing re-derivation cannot recompute",
                        events, now,
                    )
                    return events, outcome
                git.write(path, union)
                git.add(path)
            elif _is_code_map(path):
                # Both stage texts are read before the write
                # clears the stages, as with the entries below.
                ours_text = git.stage_text(path, 2)
                theirs_text = git.stage_text(path, 3)
                union = (
                    _union_map_text(ours_text, theirs_text)
                    if ours_text is not None and theirs_text is not None
                    else None
                )
                if union is None:
                    git.abort_merge()
                    outcome = _flag_failure(
                        state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                        f"the code map at {path} conflicted in a shape the "
                        "landing sync cannot reconcile (the rows' text "
                        "outside the ticks differs between the two sides)",
                        events, now,
                    )
                    return events, outcome
                git.write(path, union)
                git.add(path)
                map_unioned = True
            elif _is_shot_artifact(path):
                # Either side clears the conflict — the
                # re-emission after the merge replaces the
                # bytes with the merged tree's fresh render,
                # so the side taken is never the artifact
                # that lands. Both stage texts are read
                # before the write clears the stages.
                ours_text = git.stage_text(path, 2)
                if ours_text is None:
                    git.abort_merge()
                    outcome = _flag_failure(
                        state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                        f"the shot protocol artifact at {path} conflicted "
                        "in a shape the landing re-emission cannot take "
                        "(one side of the conflict is absent)",
                        events, now,
                    )
                    return events, outcome
                git.write(path, ours_text)
                git.add(path)
                shot_conflicted = True
            elif _is_benchmark_rows(path):
                # The append-only union (issue #739): every
                # stage text is read before the write clears
                # the stages. A side that rewrote a standing
                # row is not an append, and the union refuses
                # it — the conflict then flags as content,
                # like any other authored dispute.
                base_text = git.stage_text(path, 1)
                ours_text = git.stage_text(path, 2)
                theirs_text = git.stage_text(path, 3)
                union = (
                    _union_rows_text(base_text, ours_text, theirs_text)
                    if ours_text is not None and theirs_text is not None
                    else None
                )
                if union is None:
                    git.abort_merge()
                    outcome = _flag_failure(
                        state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                        f"the benchmark rows at {path} conflicted in a shape "
                        "the append-only union cannot take (a standing row "
                        "was rewritten on one side)",
                        events, now,
                    )
                    return events, outcome
                git.write(path, union)
                git.add(path)
                rows_unioned.append(path)
            elif _is_ci_workflow(path):
                # Either side clears the conflict — the
                # regeneration after the merge replaces
                # the bytes with the merged tree's fresh
                # generation from its check surfaces, so
                # the side taken is never the workflow
                # that lands.
                ours_text = git.stage_text(path, 2)
                if ours_text is None:
                    git.abort_merge()
                    outcome = _flag_failure(
                        state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                        f"the generated CI workflow at {path} conflicted "
                        "in a shape the landing regeneration cannot take "
                        "(one side of the conflict is absent)",
                        events, now,
                    )
                    return events, outcome
                git.write(path, ours_text)
                git.add(path)
                workflows_conflicted = True
            elif _is_growth_ledger(path):
                # The append-only union (issue #760): both
                # stage texts are read before the write
                # clears the stages. A side that is not a
                # list of records is not a ledger shape the
                # union can take, and the conflict then
                # flags as content, like any other authored
                # dispute.
                ours_text = git.stage_text(path, 2)
                theirs_text = git.stage_text(path, 3)
                union = (
                    _union_ledger_text(ours_text, theirs_text)
                    if ours_text is not None and theirs_text is not None
                    else None
                )
                if union is None:
                    git.abort_merge()
                    outcome = _flag_failure(
                        state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                        f"the growth ledger at {path} conflicted in a shape "
                        "the append-only union cannot take (a side is not "
                        "a list of records)",
                        events, now,
                    )
                    return events, outcome
                git.write(path, union)
                git.add(path)
                ledger_unioned = True
            else:  # an entry add/add: the landed entry keeps the name;
                # the branch's entry takes its corrected label. Both
                # stage texts are read before the add clears the stages.
                ours_text = git.stage_text(path, 2) or ""
                theirs_text = git.stage_text(path, 3) or ""
                git.write(path, theirs_text)
                git.add(path)
                target = corrections.get(path)
                if target and target != path:
                    git.write(target, ours_text)
                    git.add(target)
                    applied.add(path)
        if registry_conflicts:
            registry_conflicted = True
            regenerated_surfaces, refusal = regenerate(git.root)
            if refusal is not None:
                git.abort_merge()
                outcome = _flag_failure(
                    state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                    refusal,
                    events, now,
                )
                return events, outcome
            git.add(*sorted(REGISTRY_SURFACES))
        if not git.commit_no_edit():
            watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
            return events, {"acted": False, "reason": "commit-failed"}
        if map_unioned:
            # The union settled the rows' authored text; the
            # sync now re-derives the ticks over the merged
            # tree, and its changes commit as the act's own
            # correction, before the push.
            map_standing, refusal = sync_map(git.root)
            if refusal is not None:
                outcome = _flag_failure(
                    state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                    refusal, events, now,
                )
                return events, outcome
            if git.dirty():
                git.add_all()
                if not git.commit(MAP_COMMIT):
                    watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
                    return events, {"acted": False, "reason": "commit-failed"}
    elif git.rev_parse("HEAD") == pre:
        return events, {"acted": False, "reason": "already-up-to-date"}

    derived, skipped, refusal = rederive(git.root)
    if refusal is not None:
        outcome = _flag_failure(
            state, entry, sha, watchverdict.FLAG_BASELINE_BEYOND_GROWTH,
            refusal, events, now,
        )
        return events, outcome

    # The growth ledger's assembly runs on every act,
    # after the re-derivation: the moves it reads are the
    # re-derived baselines' moves, judged against the
    # merge base the landing was taken at, and the
    # records it appends ride the corrections commit
    # below, like the re-derivation's writes. A refusal
    # is the pawl's verdict — a move with no record the
    # machinery can assemble, or a record it refuses —
    # and flags baseline-beyond-growth, pushing nothing.
    ledger_appended, refusal = assemble_ledger(git.root)
    if refusal is not None:
        outcome = _flag_failure(
            state, entry, sha, watchverdict.FLAG_BASELINE_BEYOND_GROWTH,
            refusal, events, now,
        )
        return events, outcome

    # The shot artifact re-emission runs on every act, not
    # only when the artifact conflicted: the branch's carried
    # copy may stand behind the merged tree's generator
    # without ever conflicting, and its freshness is the
    # landing's office either way. Its write rides the
    # corrections commit below, like the re-derivation's.
    shot_reemitted, refusal = reemit_shot(git.root)
    if refusal is not None:
        outcome = _flag_failure(
            state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
            refusal, events, now,
        )
        return events, outcome

    # The CI workflows regeneration runs on every act, on
    # the same terms as the shot re-emission: a branch
    # may carry workflows behind the merged tree's check
    # surfaces without ever conflicting on them, and their
    # freshness is the landing's office either way. Its
    # writes ride the corrections commit below, like the
    # re-emission's.
    workflows_regenerated, refusal = regenerate_workflows(git.root)
    if refusal is not None:
        outcome = _flag_failure(
            state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
            refusal, events, now,
        )
        return events, outcome

    if verified_mode and not registry_conflicted:
        # The registry regeneration runs on every
        # generated-stale act, not only when the merge
        # conflicted on a surface (issue #1846): a clean
        # merge can compose a catalog that stands stale
        # against the merged sources, and its freshness
        # is the act's office either way. The
        # waiting-conflicted act (issue #1576) runs the
        # same course: its conflict classes are the same
        # family. Its writes ride the corrections commit
        # below, like the re-derivation's.
        regenerated_surfaces, refusal = regenerate(git.root)
        if refusal is not None:
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                refusal, events, now,
            )
            return events, outcome

    renames: list[tuple[str, str]] = []
    for old, new in sorted(corrections.items()):
        if old in applied or old == new:
            continue
        source = git.root / old
        if source.is_file():
            git.write(new, source.read_text(encoding="utf-8"))
            git.remove_file(old)
            renames.append((old, new))
    if git.dirty():
        git.add_all()
        if not git.commit(CORRECTION_COMMIT):
            watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
            return events, {"acted": False, "reason": "commit-failed"}

    if verified_mode:
        # The composed tree is read by the verify read
        # itself before anything pushes (issue #1846):
        # the act's cure is proved by the same read the
        # generated-surfaces check runs, or the act
        # pushes nothing and flags what the read names —
        # a surface the regeneration cannot cure is a
        # valid issue, named to a seat with its reason.
        clean, stale, refusal = verify(git.root)
        if refusal is not None:
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                refusal, events, now,
            )
            return events, outcome
        if not clean:
            named = ", ".join(stale) if stale else "unnamed surfaces"
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_GENERATED_STILL_STALE,
                "the generated surfaces still stand stale after the "
                f"merge-in and regeneration: {named}",
                events, now,
            )
            return events, outcome

    if course_mode:
        # The course's re-proof (issue #1929): the
        # board's speciation read lines, and a defect
        # can stand under a staleness tell — so the
        # composed tree re-proves the failing checks'
        # local forms before anything pushes, and a
        # speciation the re-proof overturns flags
        # course-defect with nothing pushed. The local
        # commits the course made stand unpushed in
        # the checkout; the branch on the host is
        # untouched.
        reproved, problems = reprove(git.root, base_ref, course_failing)
        if not reproved:
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_COURSE_DEFECT,
                "the re-proof over the composed tree speciated "
                "against the course: " + "; ".join(problems),
                events, now,
            )
            return events, outcome

    new_head = git.rev_parse("HEAD")
    ok, err = git.push(head_ref)
    if not ok:
        watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
        return events, {"acted": False, "reason": "push-failed", "detail": err.splitlines()[-1] if err else ""}

    watchverdict.note_reconciled(state, repo, pr, new_head)
    if course_mode:
        lines = [
            "Reconciliation act — the watcher system, on the stale-course transition.",
            "",
            f"- merged {base_ref} ({git.rev_parse(base_ref)}) into {head_ref} at {sha}",
            "- the speciation the course stood on, read from the "
            "failing checks' own lines: "
            + "; ".join(
                f"{row.get('name') or 'unnamed check'} "
                f"({row.get('species') or 'staleness'})"
                for row in course_failing
            ),
        ]
    elif generated_mode:
        lines = [
            "Reconciliation act — the watcher system, on the generated-stale transition.",
            "",
            f"- merged {base_ref} ({git.rev_parse(base_ref)}) into {head_ref} at {sha}",
            "- the landing that caused it: the base moved under this head — "
            f"its merge-base stood at {landing_base}, the base now stands "
            f"at {git.rev_parse(base_ref)}",
        ]
    elif waiting_mode:
        lines = [
            "Reconciliation act — the watcher system, on the waiting-conflicted transition.",
            "",
            f"- merged {base_ref} ({git.rev_parse(base_ref)}) into {head_ref} at {sha}",
            "- the PR stood waiting on its checks when the base moved "
            "under this head — its merge-base stood at "
            f"{landing_base}, the base now stands "
            f"at {git.rev_parse(base_ref)}",
        ]
    else:
        lines = [
            "Reconciliation act — the watcher system, on the green-unmergeable transition.",
            "",
            f"- merged {base_ref} ({git.rev_parse(base_ref)}) into {head_ref} at {sha}",
        ]
    if derived:
        lines.append(
            "- baselines re-derived at landing (the checks' own saves over "
            "the merged tree): " + ", ".join(derived)
        )
    if regenerated_surfaces:
        lines.append(
            "- registry surfaces regenerated at landing (the merged "
            "tree's own generator"
            + (", the conflict resolved by "
               "regeneration): " if registry_conflicted else
               ", regenerated over the merged tree): ")
            + ", ".join(regenerated_surfaces)
        )
    if verified_mode:
        lines.append(
            "- the composed tree read clean by the verify read "
            "(setup verify) before the push"
        )
    if course_mode:
        lines.append(
            "- the composed tree re-proved clean before the push: "
            "the prove triage over the landing range and every "
            "board-named failing test, re-run on the composed tree"
        )
    if map_unioned:
        lines.append(
            "- code map reconciled at landing: the conflicting map's "
            "rows were unioned and its ticks re-synced over the merged "
            f"tree ({map_standing} item(s) left standing for a decision)"
        )
    if shot_reemitted:
        lines.append(
            "- shot protocol artifact re-emitted at landing: "
            f"{SHOT_ARTIFACT_REL} was re-rendered by the merged "
            "tree's own generator and verified idempotent"
            + (" (the merge conflicted on it; neither side was taken)"
               if shot_conflicted else "")
        )
    if rows_unioned:
        lines.append(
            "- benchmark rows unioned at landing (the append-only "
            "union: the base's rows, then each side's appended "
            "rows, a row both sides recorded standing once): "
            + ", ".join(rows_unioned)
        )
    if workflows_regenerated:
        lines.append(
            "- CI workflows regenerated at landing: the "
            "generated workflow (.github/workflows/gameright.yml) "
            "was regenerated by the merged tree's own setup ci "
            "generator from its check surfaces and verified clean"
            + (" (the merge conflicted on a workflow; neither side was taken)"
               if workflows_conflicted else "")
        )
    if ledger_unioned:
        lines.append(
            "- growth ledger reconciled at landing: the "
            "conflicting ledger's records were unioned — both "
            "landings' records stand, the history untouched "
            "(the append-only union)"
        )
    if ledger_appended:
        lines.append(
            "- growth ledger assembled at landing: the records "
            "appended to design/baseline-growth.json, each "
            "derived from the move it verifies — "
            + "; ".join(ledger_appended)
        )
    for old, new in renames + [(o, corrections[o]) for o in sorted(applied)]:
        lines.append(f"- changelog label corrected: {old} → {new} (the chain moved)")
    lines.append(f"- new head: {new_head} — CI re-settles on the reconciled head.")
    recorded = record(repo, pr, "\n".join(lines))
    events.append({
        "kind": watchverdict.EVENT_KIND,
        "version": watchverdict.EVENT_VERSION,
        "repo": repo,
        "pr": pr,
        "head_sha": new_head,
        "verdict": "",
        "mergeable": value,
        "transition": RECONCILED,
        "trigger": trigger,
        "title": RECONCILED_TITLE,
        "remedy": "CI re-settles on the reconciled head",
        "from_head": sha,
        "merged_base": base_ref,
        "rederived": derived,
        "regenerated": regenerated_surfaces,
        "renames": [{"from": o, "to": n} for o, n in renames] +
                   [{"from": o, "to": corrections[o]} for o in sorted(applied)],
        "destination": entry["destination"],
        "source": "reconcile-act",
        "fired_at": watchverdict._iso(now),
    })
    if map_unioned:
        events[-1]["codemap_standing"] = map_standing
    if course_mode:
        events[-1]["reproved"] = True
        events[-1]["speciated"] = course_failing
    if shot_reemitted:
        events[-1]["shot_reemitted"] = True
    if rows_unioned:
        events[-1]["rows_unioned"] = rows_unioned
    if workflows_regenerated:
        events[-1]["workflows_regenerated"] = True
    if ledger_appended:
        events[-1]["ledger_appended"] = ledger_appended
    outcome = {"acted": True, "head": new_head, "recorded": recorded}
    return events, outcome


def reconcile_act_command(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch reconcile-act``:
    perform the reconciliation for one registered PR
    from a saved PR read and a checkout of its branch,
    firing the act's events into the sink."""
    repo, pr, problem = watch._repo_pr(ctx)
    if problem:
        return watch._refusal(ctx, [f"watch reconcile-act: {problem} Nothing was written."], "bad-registration")
    checkout = str(getattr(ctx.args, "checkout", "") or "")
    if not checkout:
        return watch._refusal(ctx, ["watch reconcile-act names the checkout of the PR's branch (--checkout). Nothing was written."], "bad-registration")
    for gate in (
        github_stand_down(
            Path(checkout).expanduser(), "The reconcile act",
            "the act's merge of the pull request and its label correction",
        ),
        read_only_stand_down(
            Path(checkout).expanduser(), "The reconcile act",
            "the act's merge of the pull request",
        ),
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            return gate.status, dict(gate.fields)
    path = watch.state_path(ctx)
    state, problem = watch.load_state(path)
    if problem:
        return watch._refusal(ctx, [f"watch reconcile-act: {problem} Nothing was written."], "bad-state")
    entry = watchverdict.find_registration(state, repo, pr)
    if entry is None:
        return watch._refusal(
            ctx,
            [f"watch reconcile-act: {repo} #{pr} is not registered; register it first. Nothing was written."],
            "not-registered",
        )
    read_arg = str(getattr(ctx.args, "pr_read", "") or "")
    try:
        pr_read = json.loads(Path(read_arg).expanduser().read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return watch._refusal(ctx, [f"watch reconcile-act: the PR read at {read_arg} cannot be read ({exc})."], "bad-read")
    if not isinstance(pr_read, dict):
        return watch._refusal(ctx, [f"watch reconcile-act: the PR read at {read_arg} is not a pull-request read (no object at its head)."], "bad-read")
    events, outcome = reconcile_act(state, entry, pr_read=pr_read, checkout=checkout)
    watch.save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        watch.append_events(Path(sink).expanduser(), events)
    fields = {"repo": repo, "pr": pr, "events": len(events), "acted": outcome["acted"]}
    if outcome["acted"]:
        ctx.out.line(
            f"reconciled: {repo} #{pr} — base merged in; new head {outcome['head']}; "
            "CI re-settles on the reconciled head."
        )
        fields["head"] = outcome["head"]
        return "PASS", fields
    reason = outcome["reason"]
    if reason == "flagged":
        flag = next(e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION)
        ctx.out.line(f"flags: {flag['flag']} for {repo} #{pr} — issue: {flag['issue']}")
        fields["flag"] = outcome["flag"]
        return "PASS", fields
    if reason in ("checkout-failed", "commit-failed", "push-failed"):
        ctx.out.line(f"watch reconcile-act: the act failed ({reason}) for {repo} #{pr}; the failure is counted in the watch state.")
        fields["error"] = reason
        return "FAIL", fields
    ctx.out.line(f"watch reconcile-act: nothing to reconcile for {repo} #{pr} ({reason}).")
    fields["reason"] = reason
    return "INFO", fields


def label_check(state, entry, *, checkout, git=None, base_ref="origin/main",
                now=None) -> tuple[list[dict], dict]:
    """The label-staleness read for one registered PR
    (issue #669): judge the claimed changelog labels on
    the branch standing in ``checkout`` against the
    live chain at ``base_ref``, through the landing
    step's own plan — the same plan the reconcile act
    corrects by. Returns (events, outcome): the named
    "entry label stale" transition when the read finds
    a claim taken and it has not fired for this head.
    The read is the trigger and the whole of the
    watcher's part — nothing here renames, merges, or
    pushes; the correction is the landing step's and
    the act's. A checkout standing on another branch
    than the registration's, an unreadable base, or a
    chain no plan stands over (a pooled pool) checks
    nothing and says which."""
    repo, pr = entry["repo"], int(entry["pr"])
    git = git if git is not None else Git(checkout)
    if not git.fetch():
        return [], {"checked": False, "reason": "fetch-failed"}
    watched = entry.get("branch") or ""
    standing = git.current_branch()
    if watched and standing != watched:
        return [], {"checked": False, "reason": "wrong-branch", "branch": standing}
    if not git.rev_parse(base_ref):
        return [], {"checked": False, "reason": "base-unreadable"}
    sha = git.rev_parse("HEAD")
    if not sha:
        return [], {"checked": False, "reason": "no-head"}
    branch_entries = [p for p in git.diff_names(base_ref, "HEAD") if _is_entry(p)]
    stale = label_staleness(git, base_ref, branch_entries) if branch_entries else []
    if stale is None:
        return [], {"checked": False, "reason": "no-plan", "head": sha}
    watchverdict.note_label_stale(state, repo, pr, sha, stale)
    events = watchverdict._label_stale_transition(state, entry, sha, "label-check", now)
    return events, {"checked": True, "head": sha, "stale": stale}


def label_check_command(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch label-check``:
    read one registered PR's claimed changelog labels
    against the live chain from a checkout of its
    branch, and fire the named label-stale transition
    into the sink when a landing ahead has taken one."""
    repo, pr, problem = watch._repo_pr(ctx)
    if problem:
        return watch._refusal(ctx, [f"watch label-check: {problem} Nothing was written."], "bad-registration")
    checkout = str(getattr(ctx.args, "checkout", "") or "")
    if not checkout:
        return watch._refusal(ctx, ["watch label-check names the checkout of the PR's branch (--checkout). Nothing was written."], "bad-registration")
    down = git_stand_down(
        Path(checkout).expanduser(), "The label check",
        "the read of the checkout's chain against the claimed labels",
    )
    if down is not None:
        for line in down.lines:
            ctx.out.line(line)
        return down.status, dict(down.fields)
    path = watch.state_path(ctx)
    state, problem = watch.load_state(path)
    if problem:
        return watch._refusal(ctx, [f"watch label-check: {problem} Nothing was written."], "bad-state")
    entry = watchverdict.find_registration(state, repo, pr)
    if entry is None:
        return watch._refusal(
            ctx,
            [f"watch label-check: {repo} #{pr} is not registered; register it first. Nothing was written."],
            "not-registered",
        )
    base_ref = str(getattr(ctx.args, "base_ref", "") or "") or "origin/main"
    events, outcome = label_check(state, entry, checkout=checkout, base_ref=base_ref)
    watch.save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        watch.append_events(Path(sink).expanduser(), events)
    fields = {"repo": repo, "pr": pr, "events": len(events), "checked": outcome["checked"]}
    if outcome["checked"]:
        fields["head"] = outcome["head"]
        fields["stale"] = len(outcome["stale"])
        if events:
            event = events[0]
            ctx.out.line(
                f"fires: {event['title']} for {repo} #{pr} at {event['head_sha']} "
                f"(source: label-check) — remedy: {event['remedy']}."
            )
            for row in outcome["stale"]:
                ctx.out.line(
                    f"stale: {changelog.UNRELEASED_REL}/{row['name']} claims "
                    f"{row['claimed']}, taken — the chain assigns {row['assigned']}."
                )
            fields["transition"] = watchverdict.LABEL_STALE
        elif outcome["stale"]:
            ctx.out.line(
                f"watch label-check: {repo} #{pr} at {outcome['head']} stands "
                "stale, and the transition already fired for this head."
            )
        else:
            ctx.out.line(
                f"watch label-check: no claimed label stands stale for "
                f"{repo} #{pr} at {outcome['head']}."
            )
        return "PASS", fields
    reason = outcome["reason"]
    fields["reason"] = reason
    if reason == "no-plan":
        ctx.out.line(
            f"watch label-check: no landing plan stands over {repo} #{pr}'s "
            "chain (a pooled pool's names cannot collide, or the chain "
            "cannot be read) — the label-stale condition has nothing to "
            "fire on."
        )
        return "INFO", fields
    if reason == "wrong-branch":
        ctx.out.line(
            f"watch label-check: the checkout stands on "
            f"{outcome['branch'] or 'no branch'}, and the registration "
            f"watches {entry.get('branch') or 'another branch'}; nothing "
            "was read."
        )
        return "FAIL", fields
    ctx.out.line(f"watch label-check: the read failed for {repo} #{pr} ({reason}); nothing was judged.")
    fields["error"] = reason
    return "FAIL", fields
