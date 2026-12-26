"""Generated files, pulled and remade before a pull request
opens: the act `gameright setup generate` runs (issue #1505).

The Author's direction: "I feel like a programmatic pull and
remake of the generated files should be part of the process
before creating a PR. Can probably be routed directly into
whatever GR tools create PRs." The cost of doing it late
stands on the issue's face: a seat whose generated surfaces
drifted under it paid the drift as board rounds inside the
PR — the registry and showcase surfaces regenerated, the
framing entries written, the baseline pins moved, each cure
discovered by a red and made by hand in a PR that had opened
uncomposed. The work is deterministic and known in advance;
only its position in the process was wrong.

Three acts, one call, in the seat's own tree before the PR
opens:

- **The pull** — the remote's default branch is fetched and
  the branch's currency judged, so the remake judges the
  tree the PR will actually be read against. The fetch
  moves no branch; a merge (or a fast-forward of the
  default branch itself) is a branch-moving act, and the
  act performs one only when it is asked, by ``--merge``:
  unasked, a branch that stands behind the default refuses
  in plain words, naming the merge it did not run and the
  two ways forward. The refusal's ground is GR #1676's
  phantom-merge audit: the default-on merge ran silently
  in whatever tree the command was invoked in — two review
  trees standing on another author's branches were merged
  under their seats, each composition cured by hand — and
  a regeneration command's first act being an unasked
  merge is the defect, whatever its cost. Asked, the merge
  is the report's headline: its line stands first, before
  any render line, naming itself the act's first act.
- **The remake** — every generated surface the merge driver
  declares (the same declarations, from
  :func:`mergeregen.surface_generated`: the registry
  surfaces, the roadmap render, the code-map sync, the size
  baselines, the CI workflows, a carried showcase site) is
  regenerated over the pulled tree, by its generator, never
  by hand. Each surface renders through the same dispatch
  the commit-time hook, the merge resolver and the verify
  read run (:func:`commitrender._render_surface`), and each
  renders twice and must settle — the double-render
  idempotence law the landing checks stand on. No second
  registry and no second renderer stands in this module:
  the registry surface's render runs the tree's own
  generation, as it does everywhere this machinery renders
  it. The benchmark summaries stand outside the set, as
  they do in the hook and the verify read (their retirement
  is graded on issue #1231), and are named as outside.
- **The staging** — what the renders changed is staged, in
  the commit-time hook's form, so the seat's next commit
  carries the composed surfaces and the PR opens composed:
  its first board round reads the work, not the drift.

Two surfaces carry their own forms, as they do everywhere
this machinery renders them. The roadmap render derives
from the live board, so its two passes stand on one board
(the first captures the board it read, the second renders
against it — the one-board discipline, issue #1257). The
baselines render is the landing derivation: it names the
pulled ref — the same commit MERGE_HEAD named during the
pull's merge — or HEAD when the branch already stood
current, the baselines render's standing form (the
committed tree as its own incoming side). Growth beyond
every recorded claim refuses the render, and so refuses
this act, in the derivation's own words: a raise still
takes its recorded, deliberate act, never a silent banking
by a pre-PR remake.

The refusals, in plain words: a tree that is not a git
tree; surfaces that cannot be read; a merge already in
progress (that state belongs to the commit and the merge
resolver, not this call); a detached head (the pull merges
into a branch, and a detached tree has none to name); a
pull whose merge stops on conflicts — the generated ones
name the resolver (`gameright setup merge-driver`), the
rest are a person's to resolve, the merge is left standing
exactly as it stopped, and nothing is rendered over a
half-merged tree. A render that fails, or does not settle,
refuses likewise and names its surface; the surfaces
already remade stand remade, and the act is re-runnable —
a second run over a composed tree renders everything and
changes nothing.

The remake is gated (issue #1717): a surface regenerates
only when its own inputs moved for it — its declared
sources and its own outputs, priced from the tree's own
state by :mod:`gameright.core.generategate`, never a clock
or a seat's say-so — and a surface whose inputs stand
exactly as its last settled render left them is left
untouched and named gated in the report. The roadmap's
board input is priced by capturing the board read first,
in the composed one-request form the roadmap's capture
action stands on, so a no-change run's whole board cost
is that one request. ``--full`` runs the remake ungated,
every surface rendered in the standing form; a gated run
and a full run over the same tree state produce identical
surfaces, byte for byte.

``--no-pull`` runs the remake alone over the standing tree:
the form a caller that has just pulled by hand, or a tree
with no remote to pull, receives. Under a local-git posture
the pull leg finds no remote default branch and stands down
by name in the report while the remake proceeds; under the
none posture the whole act stands down, as its sibling
setup acts do — the pull is a git act and the staging is
one too.

What this module never does: it never pushes, never opens
the pull request (no GameRight tool does — seats open PRs
with `gh`, and this act is the step the seat form runs
immediately before), and never weakens a gate: the remake
precedes the same gates, and the cheap gates and the
re-gate still read the composed tree. Its post-merge
sibling is GR #1403's freeze-pull-generate — composed
before the PR opens, regenerated after it lands; the pair
covers the PR's whole life.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from . import cisetup, generategate, mergeregen
from .commitrender import EXCLUDED_SURFACES, README_REL, _invocation, _render_surface, _run_cli
from .found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from .mergeregen import surface_generated

__all__ = [
    "generate",
    "generate_all_run",
]

REMOTE = "origin"


def _merge_in_progress(root: Path) -> bool:
    """Whether a merge stands in progress in this tree."""
    code, out, _err = _git(root, "rev-parse", "--verify", "--quiet", "MERGE_HEAD")
    return code == 0 and bool(out.strip())


def _current_branch(root: Path) -> str:
    """The branch the tree stands on, or "" on a detached head."""
    code, out, _err = _git(root, "symbolic-ref", "--short", "-q", "HEAD")
    return out.strip() if code == 0 else ""


def _default_ref(root: Path) -> tuple[str, str]:
    """(the remote's default branch ref, its branch name) —
    ("", "") when no remote default can be read: the remote
    names its own head (origin/HEAD), and origin/main stands
    as the fallback reading."""
    code, out, _err = _git(
        root, "symbolic-ref", "--short", "-q", f"refs/remotes/{REMOTE}/HEAD"
    )
    if code == 0 and out.strip():
        ref = out.strip()
        return ref, ref.split("/", 1)[1] if "/" in ref else ref
    code, _out, _err = _git(
        root, "rev-parse", "--verify", "--quiet", f"{REMOTE}/main"
    )
    if code == 0:
        return f"{REMOTE}/main", "main"
    return "", ""


def _is_ancestor(root: Path, ref: str, of: str) -> bool:
    """Whether `ref` is an ancestor of `of` (fully contained)."""
    code, _out, _err = _git(root, "merge-base", "--is-ancestor", ref, of)
    return code == 0


def _conflicted_paths(root: Path) -> list[str]:
    """The paths a stopped merge leaves conflicted."""
    code, out, _err = _git(root, "diff", "--name-only", "--diff-filter=U")
    if code != 0:
        return []
    return sorted(line for line in out.splitlines() if line.strip())


def _pull_refusal(root: Path, ref: str, err: str) -> Found:
    """The refusal for a pull whose merge stopped: the
    generated conflicts name the merge resolver, the rest
    are a person's, the merge stands exactly as it stopped,
    and nothing was rendered over it."""
    conflicts = _conflicted_paths(root)
    declared, problems = surface_generated(root)
    generated: list[str] = []
    if not problems:
        generated = [
            path
            for path in conflicts
            if mergeregen.surface_for_path(declared, path) is not None
        ]
    hands = [path for path in conflicts if path not in generated]
    lines = [
        f"The pull of {ref} stopped on conflicts, so nothing "
        "was rendered: a remake over a half-merged tree would "
        "bake the conflict into the generated files. The "
        "merge stands exactly as it stopped."
    ]
    if generated:
        lines.append(
            "These conflicted files are generated surfaces' "
            "own — the merge resolver regenerates them from "
            "the merged tree: `gameright setup merge-driver`."
        )
        lines += [f"  generated: {path}" for path in generated]
    if hands:
        lines.append(
            "These conflicted files are a person's to resolve "
            "by hand:"
        )
        lines += [f"  conflicted: {path}" for path in hands]
    if not conflicts:
        tail = [line for line in err.splitlines() if line.strip()]
        lines = [
            f"The pull of {ref} did not complete, so nothing "
            "was rendered. git's answer ended:"
        ]
        lines += [f"  {line}" for line in tail[-5:]]
    lines.append(
        "Finish the merge (or abort it), then run the act "
        "again — over a composed tree it renders everything "
        "and changes nothing."
    )
    return Found(
        lines=lines,
        status="FAIL",
        fields={
            "error": "pull-stopped",
            "pull_ref": ref,
            "conflicted": ",".join(conflicts),
        },
    )


def _pull_not_asked(
    root: Path, ref: str, branch: str, *, fast_forward: bool
) -> Found:
    """The refusal for a pull that would move the branch
    when no merge was asked (issue #1676): the act fetched
    and judged, and stops there — a regeneration command
    does not merge into a branch unasked, in whatever tree
    it was invoked in. The refusal names the move it did
    not make and both ways forward: the merge by hand, or
    the act asked to perform it with `--merge`, where it
    stands as the report's headline."""
    move = (
        f"fast-forward {branch} to {ref}"
        if fast_forward
        else f"merge {ref} into {branch}"
    )
    return Found(
        lines=[
            f"The pull fetched {ref}, and {branch} does not "
            f"stand current with it: composing this tree "
            f"would {move}. The act did not — a regeneration "
            "does not move a branch unasked, in whatever "
            "tree it is invoked in (issue #1676: two review "
            "trees standing on another author's branches "
            "were merged under their seats by this leg's "
            "default, and each composition was cured by "
            "hand). Nothing was rendered.",
            "The ways forward: make the merge yourself "
            f"(`git merge --no-edit {ref}`) and run the act "
            "again — over a current branch it proceeds — or "
            "run the act with --merge, and the act performs "
            "the merge as its headline act, announced first, "
            "before any rendering.",
        ],
        status="FAIL",
        fields={
            "error": "pull-not-asked",
            "pull_ref": ref,
            "branch": branch,
        },
    )


def _pull(
    root: Path, *, merge: bool = False
) -> tuple[list[str], str, Found | None]:
    """The pull leg: (report lines, the baselines derivation's
    claims ref, a refusal or None).

    The claims ref names the incoming side the landing
    derivation judges the pulled tree against: the pulled
    ref itself when this leg merged it in (the commit
    MERGE_HEAD named during the merge), HEAD when the branch
    already stood current (the baselines render's standing
    form). A tree whose remote names no default branch pulls
    nothing: the leg stands down by name in the report and
    the remake proceeds over the standing tree. A pull that
    would move the branch — a merge into a seat branch, a
    fast-forward of the default branch itself — runs only
    when `merge` asks for it (issue #1676); unasked, the leg
    refuses with `_pull_not_asked` after the fetch."""
    if _merge_in_progress(root):
        return [], "", Found(
            lines=[
                "A merge already stands in progress in this "
                "tree, so the pull does not start: that state "
                "belongs to the commit and the merge resolver, "
                "not this call. Finish the merge (or abort "
                "it), then run the act again. Nothing was "
                "rendered."
            ],
            status="FAIL",
            fields={"error": "merge-in-progress"},
        )
    branch = _current_branch(root)
    if not branch:
        return [], "", Found(
            lines=[
                "This tree stands on a detached head, so "
                "there is no branch for the pull to merge "
                "into. Name the branch the PR will stand on "
                "(`git switch <branch>`), or run with "
                "--no-pull to remake over the standing tree. "
                "Nothing was rendered."
            ],
            status="FAIL",
            fields={"error": "detached-head"},
        )
    code, _out, _err = _git(root, "fetch", REMOTE, timeout=300)
    ref, default_branch = _default_ref(root)
    if code != 0 or not ref:
        return [
            f"The pull stood down: no default branch could "
            f"be read from {REMOTE}, so nothing was pulled "
            "and the remake judges the standing tree."
        ], "HEAD", None
    if branch == default_branch:
        if _is_ancestor(root, ref, "HEAD"):
            if _is_ancestor(root, "HEAD", ref):
                return [
                    f"Pull: the tree stands on {default_branch} "
                    f"itself, already current with {ref}; "
                    "nothing to pull."
                ], "HEAD", None
            return [
                f"Pull: the tree stands on {default_branch} "
                f"itself, ahead of {ref} by its own commits; "
                "there is nothing for a pull to bring in, and "
                "the remake judges the standing tree."
            ], "HEAD", None
        if _is_ancestor(root, "HEAD", ref):
            if not merge:
                return [], "", _pull_not_asked(
                    root, ref, branch, fast_forward=True
                )
            code, _out, err = _git(
                root, "merge", "--ff-only", ref, timeout=300
            )
            if code != 0:
                return [], "", _pull_refusal(root, ref, err)
            return [
                f"Pull: --merge was asked, and the merge is "
                f"the act's first act — {default_branch} "
                f"fast-forwarded to {ref} before anything "
                "was rendered."
            ], "HEAD", None
        return [], "", Found(
            lines=[
                f"The tree stands on {default_branch} itself, "
                f"and it has diverged from {ref}: neither "
                "contains the other, so no fast-forward "
                "stands. A seat branch is where a pull "
                "composes — switch to one, or settle the "
                "default branch's divergence by its own "
                "acts. Nothing was rendered."
            ],
            status="FAIL",
            fields={"error": "default-branch-diverged", "pull_ref": ref},
        )
    if _is_ancestor(root, ref, "HEAD"):
        return [
            f"Pull: {ref} already stands in {branch}; the "
            "branch is current with the default branch."
        ], "HEAD", None
    if not merge:
        return [], "", _pull_not_asked(
            root, ref, branch, fast_forward=False
        )
    code, _out, err = _git(root, "merge", "--no-edit", ref, timeout=300)
    if code != 0:
        return [], "", _pull_refusal(root, ref, err)
    return [
        f"Pull: --merge was asked, and the merge is the "
        f"act's first act — {ref} merged into {branch} "
        "before anything was rendered."
    ], ref, None


def _tracked_paths(root: Path) -> set[str]:
    """Every path the index tracks — the staging filter's
    second arm (a render that deletes a tracked output has
    no file left to test)."""
    code, out, _err = _git(root, "ls-files", "-z")
    if code != 0:
        return set()
    return {token for token in out.split("\0") if token}


def generate_all_run(
    root: Path, *, pull: bool = True, merge: bool = False,
    full: bool = False,
) -> Found:
    """The pre-PR act: pull the default branch in, remake
    every generated surface over the pulled tree, and stage
    what the renders changed.

    Refuses — in plain words, rendering nothing — when the
    tree is not a git tree, when its surfaces cannot be
    read, and on the pull's own refusals (a merge in
    progress, a detached head, a merge the pull stopped,
    and — since issue #1676 — a pull that would move the
    branch when no merge was asked: `merge` is the ask).
    A render that fails or does not settle refuses after
    its surface, naming it; the surfaces already remade
    stand remade in the working tree, unstaged, and the
    act is re-runnable.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to pull and remake the generated surfaces of")
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not inside a git working tree, so "
                "there is no branch to pull into and no tree "
                "to remake. Nothing was rendered."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    top = Path(out.strip())
    lines: list[str] = []
    claims_ref = "HEAD"
    pulled_ref = ""
    if pull:
        pull_lines, claims_ref, refusal = _pull(top, merge=merge)
        if refusal is not None:
            return refusal
        lines += pull_lines
        pulled_ref = claims_ref if claims_ref != "HEAD" else ""
    else:
        lines.append(
            "Pull: stood down by --no-pull; the remake judges "
            "the standing tree."
        )
        if _merge_in_progress(top):
            return Found(
                lines=[
                    "A merge stands in progress in this tree, "
                    "so nothing was rendered: a remake over a "
                    "half-merged tree would bake the merge's "
                    "unfinished state into the generated "
                    "files. Finish the merge (or abort it), "
                    "then run the act again."
                ],
                status="FAIL",
                fields={"error": "merge-in-progress"},
            )
    declared, problems = surface_generated(top)
    if problems:
        lines = [
            "The tree's generated surfaces could not be read, "
            "so nothing was rendered:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        return Found(
            lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"}
        )
    excluded = [key for key in EXCLUDED_SURFACES if key in declared]
    for key in excluded:
        del declared[key]
    if not declared:
        lines.append(
            "This tree carries no generated surface with a "
            "render, so there is nothing to remake."
        )
        return Found(
            lines=lines,
            status="PASS",
            fields={"pulled_ref": pulled_ref, "surfaces": "", "remade": "", "files": "", "gated": ""},
        )
    board_dir = tempfile.TemporaryDirectory(prefix="gameright-generate-board-")
    board_snapshot = (
        Path(board_dir.name) / "board-records.json" if "roadmap" in declared else None
    )
    remade: dict[str, list[str]] = {}
    fresh: list[str] = []
    gated: list[str] = []
    # The gate (issue #1717): the recorded state and the
    # tree's priced identities, taken once up front. `--full`
    # leaves both standing empty and the run renders in the
    # standing form throughout; a tree git cannot price does
    # the same, the gate simply not standing there.
    gate_state: dict | None = None
    gate_ids: dict[str, str] | None = None
    if not full:
        gate_state = generategate.load_state(top)
        gate_ids = generategate.tree_file_ids(top)
        if gate_ids is None:
            gate_state = None
    # The roadmap's board input, priced before any render:
    # the capture act takes the whole board read — in its
    # composed one-request form when the board fits the
    # scope — into a snapshot both render passes then stand
    # on, and the snapshot's digest is the gate's board
    # extra. A capture that does not stand leaves the
    # roadmap ungated this run and its passes in the
    # standing form, exactly as an ungated run renders them.
    board_captured = False
    board_extra = ""
    render_snapshot = board_snapshot
    if gate_ids is not None and "roadmap" in declared:
        capture_path = Path(board_dir.name) / "board-capture.json"
        code, output = _run_cli(
            top,
            [
                "doc", "roadmap", "capture", "--root", str(top),
                "--board-records-out", str(capture_path),
            ],
            "gameright-generate-capture-",
        )
        if code == 0 and " captured=1" in output and capture_path.is_file():
            board_captured = True
            board_extra = cisetup._file_digest(
                Path(board_dir.name), "board-capture.json"
            )
            render_snapshot = capture_path
        elif code == 0 and " captured=0" in output and "RESULT PASS" in output:
            board_captured = True
            board_extra = "board:uncited"
            render_snapshot = capture_path
    try:
        for key, surface in declared.items():
            extras: dict[str, str] = {}
            extra_paths: tuple[str, ...] = ()
            out_paths = tuple(surface.paths)
            if key == "showcase":
                out_paths = tuple(mergeregen._showcase_paths(top))
            if key == "roadmap":
                extra_paths = (README_REL,)
                if board_captured:
                    extras["board"] = board_extra
            if key == "baselines":
                extras["claims-ref"] = claims_ref
            gate_ok = gate_ids is not None and not (
                key == "roadmap" and not board_captured
            )
            if gate_ok:
                assert gate_state is not None and gate_ids is not None
                inputs_now = generategate.surface_inputs(
                    surface, gate_ids, extra_paths
                )
                if generategate.stands(
                    gate_state, key, inputs_now, extras, top, out_paths
                ):
                    gated.append(key)
                    continue
            before = mergeregen._surface_digests(top, surface)
            digests: list[dict[str, str]] = []
            for board_pass in (1, 2):
                code, output = _render_surface(
                    top,
                    key,
                    board_snapshot=(
                        render_snapshot if key == "roadmap" else board_snapshot
                    ),
                    board_pass=board_pass,
                    claims_ref=claims_ref if key == "baselines" else None,
                    board_captured=board_captured and key == "roadmap",
                )
                if code != 0:
                    tail = [
                        line for line in output.splitlines() if line.strip()
                    ]
                    fail_lines = list(lines)
                    fail_lines.append(
                        f"`{_invocation(key, claims_ref if key == 'baselines' else None)}` "
                        "did not succeed, so the remake does "
                        "not stand. Its output ended:"
                    )
                    fail_lines += [f"  {line}" for line in tail[-5:]]
                    fail_lines.append(
                        "The surfaces already remade stand "
                        "remade in the working tree, unstaged; "
                        "the rest stand as they were. Cure the "
                        "render, then run the act again."
                    )
                    return Found(
                        lines=fail_lines,
                        status="FAIL",
                        fields={
                            "error": "render-failed",
                            "surface": key,
                            "surfaces": ",".join(declared),
                            "remade": ",".join(remade),
                        },
                    )
                digests.append(mergeregen._surface_digests(top, surface))
            if digests[0] != digests[1]:
                unsettled = sorted(
                    path
                    for path in set(digests[0]) | set(digests[1])
                    if digests[0].get(path) != digests[1].get(path)
                )
                fail_lines = list(lines)
                fail_lines.append(
                    "The regeneration did not settle: a "
                    f"second render pass over the tree the "
                    f"first produced changed the {key} "
                    "surface's files again:"
                )
                fail_lines += [f"  unsettled: {path}" for path in unsettled]
                fail_lines.append(
                    "A render that moves its own output is a "
                    "defect in the render or its source — fix "
                    "it, then run the act again."
                )
                return Found(
                    lines=fail_lines,
                    status="FAIL",
                    fields={
                        "error": "render-not-idempotent",
                        "surface": key,
                        "files": ",".join(unsettled),
                        "surfaces": ",".join(declared),
                    },
                )
            moved = sorted(
                path
                for path in set(before) | set(digests[0])
                if before.get(path) != digests[0].get(path)
            )
            if moved:
                remade[key] = moved
            else:
                fresh.append(key)
            if gate_state is not None:
                ids_after = generategate.tree_file_ids(top)
                if ids_after is not None:
                    gate_ids = ids_after
                    out_after = out_paths
                    if key == "showcase":
                        out_after = tuple(mergeregen._showcase_paths(top))
                    generategate.record(
                        gate_state,
                        key,
                        generategate.surface_inputs(
                            surface, ids_after, extra_paths
                        ),
                        extras,
                        top,
                        out_after,
                    )
                    generategate.save_state(top, gate_state)
    finally:
        board_dir.cleanup()
    candidates: list[str] = []
    for key in declared:
        candidates += list(declared[key].paths)
        if key == "showcase":
            candidates += list(mergeregen._showcase_paths(top))
        if key == "roadmap":
            candidates.append(README_REL)
    candidates = sorted(set(candidates))
    tracked = _tracked_paths(top)
    # The staging set is the surfaces this act owns, never
    # the tree's ignored derived outputs (issue #1800): a
    # derived output standing unversioned under issue
    # #1747's settled form — the baselines' JSON fold, the
    # registry's machine-read catalogue, the showcase site —
    # is not named into the add, because git refuses an add
    # that names an ignored path, and the refusal would fail
    # an act whose composition stands.
    ignored = _ignored_paths(top, candidates)
    addable = [
        rel
        for rel in candidates
        if rel not in ignored
        and ((top / rel).is_file() or rel in tracked)
    ]
    staged: list[str] = []
    if addable:
        code, _out, err = _git(top, "add", "--", *addable)
        if code != 0:
            lines.append(
                "The renders settled, but staging their "
                f"output did not succeed: {err.strip()} The "
                "regenerated files stand in the working "
                "tree, unstaged."
            )
            return Found(
                lines=lines,
                status="FAIL",
                fields={
                    "error": "staging-failed",
                    "surfaces": ",".join(declared),
                    "remade": ",".join(remade),
                },
            )
        # The staged set is read back from the index, not
        # from this run's render delta: an earlier partial
        # run of the act (a refusal cured, the act re-run)
        # leaves its remade files standing unstaged, and
        # the composed set the seat's commit must carry is
        # every declared output standing changed against
        # HEAD, whenever the act's renders changed it.
        code, out, _err = _git(
            top, "diff", "--cached", "--name-only", "--", *addable
        )
        if code == 0:
            staged = sorted(
                line for line in out.splitlines() if line.strip()
            )
    for key in declared:
        if key in remade:
            lines.append(f"Remade: the {key} surface.")
            lines += [f"  remade: {path}" for path in remade[key]]
        elif key in gated:
            lines.append(
                f"Gated: the {key} surface — its inputs stand "
                "exactly as its last settled render left them, "
                "so nothing was regenerated."
            )
        else:
            lines.append(
                f"Fresh: the {key} surface — its files "
                "already matched their settled render."
            )
    if staged:
        lines.append(
            "The regenerated files stand staged, so the "
            "seat's next commit carries them:"
        )
        lines += [f"  staged: {path}" for path in staged]
    elif remade:
        lines.append(
            "The remade surfaces' outputs stand unversioned "
            "under the tree's ignore rules, so nothing "
            "further stands staged."
        )
    else:
        lines.append(
            "Every generated surface was already fresh; "
            "nothing further stands staged."
        )
    for key in excluded:
        lines.append(
            f"The {key} surface stands outside the "
            "generate set (its retirement is graded on "
            "issue #1231) and was not rendered."
        )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "pulled_ref": pulled_ref,
            "surfaces": ",".join(declared),
            "remade": ",".join(remade),
            "fresh": ",".join(fresh),
            "gated": ",".join(gated),
            "files": ",".join(staged),
        },
    )


def generate(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup generate``."""
    root = _root(ctx)
    down = git_stand_down(
        root,
        "The pre-PR generation",
        "the pull and the staging — there is no branch to "
        "pull into and no index to stage into",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found = generate_all_run(
        root,
        pull=not bool(getattr(ctx.args, "no_pull", False)),
        merge=bool(getattr(ctx.args, "merge", False)),
        full=bool(getattr(ctx.args, "full", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
