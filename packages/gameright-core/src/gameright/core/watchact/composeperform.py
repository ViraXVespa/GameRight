from __future__ import annotations

"""The composition act's performance (DD #3095
slice 2; GR #2511): the board read, the checkout's
ground, the five functions in standing order, and
the composition performed — the pre-composition
head re-stood, merged to the tip, committed in the
act's form, and pushed under a lease naming the
judged head. The judgment stands in :mod:`.compose`;
the act's orchestration in :mod:`.composeact`. The
seams (the steps runner above all) inject for the
suite's proof over local git trees.

The merge step carries the standing baseline rule
(GR #2540): a merge that stops on conflicts
confined to the generated baseline surfaces folds
them over the merged claims — the reconcile act's
union, in :func:`_fold_merge_conflicts` — and
completes, the chaining step re-deriving the
folded baselines over the merged tree; only the
work's own files refuse. The fold stands widened
beside it (GR #2966): a conflict confined to the
code map's surfaces, both sides appending from one
base, folds by the append union — each side's
insertions composed, no base text either side
rewrote — because two landings appending to the
one authored row is the map's ordinary growth,
not a dispute; a side that rewrote or removed
what the other appended to refuses as content,
like any other authored dispute.

The re-stand replays the branch's work over a
standing composition by cherry-pick, and a merge
commit among it — the branch's hand merging the
tip in, the cure the act's own refusals prescribe
— re-stands as a merge (GR #2966): a new commit
carrying the merge's own tree and message,
parented on the re-stood head and on the merge's
own later parents, so the re-stood head descends
from the tip the hand merged and the composition's
merge reads the hand's resolutions as the branch's
own line. A pick of the merge — plain or by first
parent — replays its diff but not its ancestry,
and the merge to the tip re-presents the very
lines the hand resolved; a plain pick of a merge
commit has no parent to read and could never
stand at all, so the prescribed cure produced
exactly the form the act refused. Where a later
parent does not stand in the checkout, the
first-parent pick is the fallback: the diff
replays, the ancestry cannot. And the ground
preparation fetches the base ref where the judged
tip does not stand in the checkout, so the phantom
species — a merge failed on an unfetchable tip
object, its conflict list empty — refuses under
its own ground (``tip-unfetchable``), never as a
merge conflict.

The chaining step is a record act, not a judge
(GR #2932): it runs the landing derivation under
the composition act's own raise pair — the reason
naming the carry to the weekly consolidation act,
the issue the landing PR itself — so growth a
landing carries beyond the union of the recorded
claims is written at its measured size with the
raise record standing on its entry, carried to
the weekly act to judge. A size verdict never
refuses a composition and never disarms one: no
size check runs outside the weekly sweeps (GR
#2868's confinement), and claims are the weekly
act's to write, not a landing's to carry — so
beyond-claim growth is the ordinary landing, and
the derivation's refusals that remain are its own
defects (claims it cannot read, a derivation not
idempotent), never a size.
"""
import subprocess
import sys
from pathlib import Path

from .compose import COMPOSITION_SUBJECT
from .git import Git
from .landingboard import _gh_json
from .paths import _is_baseline, _is_code_map
from .union import _union_append_text, _union_baseline

#: The landing surfaces a branch's own change can
#: carry — the surfaces the five functions move. A
#: change carrying none of them, its head containing
#: the tip, stands composed in substance.
SURFACE_PREFIXES = (
    "changelog/unreleased/next-",
    "state/baseline-records/",
    "design/baseline-growth.d/",
    "tests/unit/smoke_fingerprints/next-",
)

#: The five functions' steps, named for the refusal
#: that names the one that held.
STEP_CHANGELOG = "changelog land"
STEP_CHAINING = "baselines chaining"
STEP_ASSEMBLY = "growth assembly"
STEP_RENDER = "ledger render"
STEP_FINGERPRINT = "fingerprint land"

#: The chaining step's raise pair (GR #2932): the
#: reason the composition act records on every entry
#: its landing derivation carries past the recorded
#: claims — in the weekly consolidation act's terms,
#: because that act is the raise's judge. The pair's
#: issue is the landing PR itself, composed in
#: :func:`perform_composition` from the board facts:
#: the growth's own record in the served repo, the
#: ref a reader of the entry opens.
CHAINING_CARRY_REASON = (
    "carried at landing to the weekly consolidation "
    "act: growth beyond the landing's recorded "
    "claims, recorded by the composition act — the "
    "weekly act judges the growth"
)




def default_board(repo: str, pr: int) -> dict:
    """The production board read for the composition
    judgment: the PR's state, its draft standing, its
    arming (the auto-merge read), and its head and
    base refs with their standing shas — every leg
    the judgment reads, from the board at act time.

    The tip is read from the base branch's live ref,
    never from the PR object: the PR object's base
    sha lags the branch — it refreshes on the PR's
    own sync events, not on the base's moves — so a
    judgment read from it composes against a stale
    tree and then stands down as already-composed
    against a tip that has already moved (GR #2782;
    specimen: DepthDriver PR #3132, composed against
    PR #3129's merge after PR #3134 had landed, its
    changelog number assigned twice). A live-ref
    read that fails fails the board read itself —
    the act's board-unreadable refusal — never a
    silent fall back to the stale PR base."""
    pr_obj = _gh_json(f"repos/{repo}/pulls/{int(pr)}")
    head = pr_obj.get("head") or {}
    base = pr_obj.get("base") or {}
    base_ref = base.get("ref") or "main"
    branch = _gh_json(f"repos/{repo}/branches/{base_ref}")
    tip_sha = (branch.get("commit") or {}).get("sha") or ""
    return {
        "number": int(pr),
        "state": pr_obj.get("state") or "",
        "draft": bool(pr_obj.get("draft")),
        "armed": pr_obj.get("auto_merge") is not None,
        "head_ref": head.get("ref") or "",
        "head_sha": head.get("sha") or "",
        "base_ref": base_ref,
        "tip_sha": tip_sha,
    }


def default_record(repo: str, pr: int, text: str) -> bool:
    """Post the act's statement on the PR's face,
    through the caller's GitHub access."""
    posted = _gh_json(
        f"repos/{repo}/issues/{int(pr)}/comments",
        method="POST", fields={"body": text})
    return bool(posted.get("id"))


_DISARM_QUERY = (
    "mutation($id: ID!) { disablePullRequestAutoMerge"
    "(input: {pullRequestId: $id})"
    " { pullRequest { number } } }")


def default_disarm(repo: str, pr: int):
    """Disarm the pull request's auto-merge (GR
    #2884): the refusal's hold on the platform's own
    landing hand, taken in the refusal's act through
    the caller's GitHub access — the platform's
    disable-auto-merge mutation, in the arming's own
    form (openboard's arm, reversed), over the pull
    request's node identity read from the board in
    the same act, and read back: a disarm that does
    not stand read back is not a disarm. Returns
    (disarmed, detail) in the arming's form — the
    caller carries a failure in the open: the
    refusal stands posted either way, and its text
    states the hold only where the disarm stands."""
    pr_obj = _gh_json(f"repos/{repo}/pulls/{int(pr)}")
    node_id = str(pr_obj.get("node_id") or "")
    if not node_id:
        return False, ("the pull request read carries "
                       "no node identity — the disarm "
                       "cannot be addressed")
    try:
        _gh_json("graphql", method="POST",
                 fields={"query": _DISARM_QUERY,
                         "id": node_id})
    except RuntimeError as exc:
        return False, str(exc)
    obj = _gh_json(f"repos/{repo}/pulls/{int(pr)}")
    if not obj.get("auto_merge"):
        return True, ""
    return False, ("the disarm does not stand on "
                   "the read-back")


def _git(checkout, *args: str) -> tuple[int, str, str]:
    proc = subprocess.run(
        ["git", "-C", str(checkout), *args],
        capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def _trailers(checkout, sha: str) -> dict:
    rc, out, _ = _git(checkout, "show", "-s", "--format=%B", sha)
    found = {}
    if rc != 0:
        return found
    for line in out.splitlines():
        key, sep, value = line.partition(":")
        if sep and key.strip() in (
                "Composed-Against", "Pre-Composition-Head"):
            found[key.strip()] = value.strip()
    return found


def ground_facts(checkout, facts: dict) -> dict:
    """The checkout's ground for the judgment: the
    standing composition on the head's first-parent
    chain (its tip and the head it was composed
    from), the work commits standing over it, whether
    the head contains the tip, and whether the
    branch's own change carries a landing surface."""
    git = Git(checkout)
    head = git.rev_parse("HEAD")
    tip = str(facts.get("tip_sha") or "")
    if tip and not git.rev_parse(tip):
        # The checkout's preparation fetched the PR's
        # branch; the tip the board names can stand
        # outside that fetch (DD #3095's phantom
        # merge-conflict: the merge then fails on an
        # object that was never attempted, with an
        # empty conflict list). Fetch the base ref in
        # the ground preparation, so the ground the
        # act judges — the merge-base, the containment
        # — is read over a tip that stands in the
        # checkout. A tip that still does not stand
        # is the performance's own refusal ground,
        # named there, never a merge conflict.
        _git(checkout, "fetch", "origin",
             str(facts.get("base_ref") or "main"))
    rc, _, _ = _git(checkout, "merge-base", "--is-ancestor",
                    tip, "HEAD")
    contains_tip = rc == 0
    rc, out, _ = _git(
        checkout, "log", "--first-parent", "--format=%H%x09%s",
        "--max-count=200", "HEAD")
    composition_sha = ""
    if rc == 0:
        for line in out.splitlines():
            sha, _, subject = line.partition("\t")
            if subject == COMPOSITION_SUBJECT:
                composition_sha = sha
                break
    ground = {
        "head_sha_local": head,
        "contains_tip": contains_tip,
        "composition_tip": None,
        "composition_sha": "",
        "recorded_pre_head": "",
        "work_over": [],
        "surfaces_stand": False,
        "pre_head": head,
    }
    ranges = []
    if composition_sha:
        trailers = _trailers(checkout, composition_sha)
        ground["composition_sha"] = composition_sha
        ground["composition_tip"] = \
            trailers.get("Composed-Against") or None
        recorded = trailers.get("Pre-Composition-Head") or ""
        ground["recorded_pre_head"] = recorded
        rc, out, _ = _git(
            checkout, "rev-list", "--first-parent",
            "--reverse", f"{composition_sha}..HEAD")
        ground["work_over"] = \
            [line for line in out.splitlines() if line]
        if recorded:
            base = git.merge_base(recorded, tip) if tip else ""
            if base:
                ranges.append(f"{base}..{recorded}")
        if ground["work_over"]:
            ranges.append(f"{composition_sha}..HEAD")
    else:
        base = git.merge_base("HEAD", tip) if tip else ""
        if base:
            ranges.append(f"{base}..HEAD")
    names: set[str] = set()
    for range_spec in ranges:
        if ".." not in range_spec:
            continue
        names.update(git.diff_names(*range_spec.split("..", 1)))
    ground["surfaces_stand"] = any(
        name.startswith(SURFACE_PREFIXES) for name in names)
    return ground


def _gameright() -> str:
    sibling = Path(sys.executable).with_name("gameright")
    return str(sibling) if sibling.exists() else "gameright"


def _steps(tip: str, merge_base: str, merged_ref: str,
           carry_pair: tuple[str, str] | None = None
           ) -> list[tuple[str, list[str]]]:
    """The five functions' invocations, in standing
    order. The chaining step carries the act's raise
    pair (GR #2932) where the performance composed
    one: the derivation then records a landing's
    beyond-claim growth as raises on its entries
    instead of refusing it. No pair — a caller that
    names no landing — leaves the derivation's
    standing discipline exactly as it stood."""
    gameright = _gameright()
    python = sys.executable
    chaining = [gameright, "prove", "baselines", "--save",
                "--landing-with", merged_ref]
    if carry_pair is not None:
        reason, issue = carry_pair
        chaining += ["--allow-raise", reason,
                     "--raise-issue", issue]
    return [
        (STEP_CHANGELOG,
         [gameright, "doc", "changelog", "land", "--merged"]),
        (STEP_CHAINING, chaining),
        (STEP_ASSEMBLY,
         [python, "tools/baseline_growth.py", "--assemble",
          "--base", merge_base]),
        (STEP_RENDER,
         [python, "tools/baseline_pawl.py", "--landed",
          "--allow-unrendered"]),
        (STEP_RENDER,
         [python, "tools/baseline_growth.py", "--write"]),
        (STEP_FINGERPRINT,
         [python, "tools/fingerprint_records.py", "land"]),
    ]


def run_steps(checkout, *, tip: str, merge_base: str,
              merged_ref: str,
              carry_pair: tuple[str, str] | None = None
              ) -> tuple[bool, str, str]:
    """The five functions in standing order over the
    merged tree. Returns (ok, the step that held, its
    tail) — a step's nonzero answer refuses the
    composition with that step's own words standing
    as the ground."""
    steps = _steps(tip, merge_base, merged_ref, carry_pair)
    for name, argv in steps:
        proc = subprocess.run(
            argv, cwd=str(checkout), capture_output=True,
            text=True)
        if proc.returncode != 0:
            tail = (proc.stdout + proc.stderr).strip()
            lines = [line for line in tail.splitlines()
                     if line.strip()]
            return False, name, lines[-1] if lines else \
                "the step answered nothing"
    return True, "", ""


def _composition_message(tip: str, pre_head: str) -> str:
    return (f"{COMPOSITION_SUBJECT}\n\n"
            f"Composed-Against: {tip}\n"
            f"Pre-Composition-Head: {pre_head}\n")


def _fold_merge_conflicts(git, conflicts):
    """The merge step's fold (GR #2540; the standing
    baseline rule carried into the composition, in
    the reconcile act's form): where the merge stops
    on conflicts confined to the surfaces the fold
    owns, fold each in its surface's form and
    complete the merge — the baseline surfaces over
    the merged claims (``_union_baseline`` over the
    two stage texts, every entry either side carries,
    at the larger banked size, with both sides' raise
    records; no side taken whole), the chaining step
    then re-deriving the folded baselines over the
    merged tree, judged against the union of the two
    sides' recorded claims; and the code map's
    surfaces by the append union (GR #2966;
    ``_union_append_text`` over the three stage
    texts — two landings appending to the one
    authored row compose, the folded text complete
    as authored content, no re-derivation owed).
    The folded file is written and staged, and the
    caller completes the merge.

    Returns (folded, ground): folded when every
    conflicted path folded; ground empty when the
    conflict is not the fold's to take (a path that
    is neither surface, or a side absent — a delete
    against a modify, a content conflict like any
    other), the caller refusing in the standing form;
    ground naming the shape when a confined
    conflict's fold cannot take a side's text — the
    refusal then names what the fold could not
    settle. An empty conflict list is never a fold
    (the phantom species stands apart, at the tip
    check above)."""
    if not conflicts:
        return False, ""
    stages = git.conflicted()
    for path in conflicts:
        if _is_baseline(path):
            if not stages.get(path, set()) >= {2, 3}:
                return False, ""
        elif _is_code_map(path):
            # The append union reads the base both
            # sides grew from: a modify against a
            # modify, all three stages standing. An
            # add against an add carries no base, and
            # a delete against a modify leaves a side
            # absent — neither is the fold's to take.
            if not stages.get(path, set()) >= {1, 2, 3}:
                return False, ""
        else:
            return False, ""
    for path in conflicts:
        if _is_baseline(path):
            union = _union_baseline(
                git.stage_text(path, 2) or "",
                git.stage_text(path, 3) or "")
            if union is None:
                return False, (
                    f"the baseline at {path} conflicted in a "
                    "shape the landing re-derivation cannot "
                    "recompute (a side is not the baseline "
                    "shape: a list of path/bytes entries)")
        else:
            union = _union_append_text(
                git.stage_text(path, 1) or "",
                git.stage_text(path, 2) or "",
                git.stage_text(path, 3) or "")
            if union is None:
                return False, (
                    f"the code map at {path} conflicted in a "
                    "shape the append fold cannot take (a "
                    "side rewrote or removed what the other "
                    "side appended to — the dispute is "
                    "authored, and the merge refuses it as "
                    "content)")
        git.write(path, union)
        git.add(path)
    return True, ""


def perform_composition(checkout, facts: dict,
                        ground: dict, *,
                        steps=None) -> dict:
    """Perform the composition in the checkout: the
    pre-composition head re-stood, merged to the tip,
    the five functions over the merged tree, the
    composition committed in the act's form and
    pushed to the PR's own branch. Returns the
    outcome: acted with the new head, or a refusal
    with its ground (nothing pushed), or push-refused
    (the head moved under the act; nothing posted)."""
    if steps is None:
        steps = run_steps
    git = Git(checkout)
    standing_head = git.rev_parse("HEAD")
    tip = str(facts.get("tip_sha") or "")
    head_ref = str(facts.get("head_ref") or "")
    if tip and not git.rev_parse(tip):
        # The ground preparation fetched the base
        # ref and the tip still does not stand in
        # this checkout: no merge can be attempted
        # over it, and the refusal names that ground
        # in its own words — the phantom species
        # (DD #3095) never again wears the merge
        # conflict's reason over an empty file list.
        return {"acted": False, "reason": "tip-unfetchable",
                "ground": "the main tip the board names "
                          f"({tip}) does not stand in the "
                          "act's checkout and could not be "
                          "fetched — no merge was attempted; "
                          "the ground is the checkout's "
                          "preparation, not the work's files"}

    def restore() -> None:
        _git(checkout, "merge", "--abort")
        _git(checkout, "cherry-pick", "--abort")
        _git(checkout, "reset", "--hard", standing_head)
        _git(checkout, "checkout", "--", ".")

    # Re-stand the pre-composition head.
    pre_head = standing_head
    if ground.get("composition_sha"):
        recorded = str(ground.get("recorded_pre_head") or "")
        if not recorded:
            return {"acted": False,
                    "reason": "composition-unreadable",
                    "ground": "the standing composition on this "
                              "branch records no pre-composition "
                              "head — the machinery cannot compose "
                              "from a head it cannot name"}
        rc, _, err = _git(checkout, "reset", "--hard", recorded)
        if rc != 0:
            restore()
            return {"acted": False, "reason": "reset-refused",
                    "ground": "the recorded pre-composition head "
                              f"could not be re-stood: "
                              f"{err.strip().splitlines()[-1] if err.strip() else ''}"}
        for sha in ground.get("work_over") or []:
            # A merge commit among the work — the
            # branch's hand merging the tip in, the
            # cure the act's own refusals prescribe —
            # re-stands as a merge (GR #2966), per
            # the module's head: commit-tree carries
            # the merge's own tree and message onto
            # the re-stood head and the merge's own
            # later parents. Where a later parent
            # does not stand in this checkout, the
            # first-parent pick is the fallback —
            # --allow-empty carries the merge that
            # brought nothing its first parent
            # lacked (a tip the branch already
            # contained): its replay is empty, and
            # the re-stand stands.
            rc, out, _ = _git(checkout, "rev-list",
                              "--parents", "-n", "1", sha)
            parents = out.split()[1:] if rc == 0 else []
            if len(parents) > 1 and all(
                    git.rev_parse(p) for p in parents[1:]):
                head = git.rev_parse("HEAD")
                rc, tree, _ = _git(checkout, "rev-parse",
                                   f"{sha}^{{tree}}")
                _, message, _ = _git(
                    checkout, "show", "-s",
                    "--format=%B", sha)
                args = ["commit-tree", tree.strip()]
                for parent in [head, *parents[1:]]:
                    args += ["-p", parent]
                args += ["-m", message.strip()]
                if rc == 0:
                    rc, out, _ = _git(checkout, *args)
                if rc == 0:
                    rc, _, _ = _git(checkout, "reset",
                                    "--hard", out.strip())
            elif len(parents) > 1:
                rc, _, _ = _git(checkout, "cherry-pick",
                                "-m", "1", "--allow-empty",
                                sha)
            else:
                rc, _, _ = _git(checkout, "cherry-pick", sha)
            if rc != 0:
                _git(checkout, "cherry-pick", "--abort")
                restore()
                return {
                    "acted": False,
                    "reason": "work-over-composition",
                    "ground": "a work commit standing over the "
                              "standing composition could not "
                              f"be re-stood on its head ({sha}) — "
                              "the conflict is the work's own, "
                              "and the branch's hand cures it"}
        pre_head = git.rev_parse("HEAD")
    merge_base = git.merge_base(pre_head, tip)

    # Merge the tip in.
    merged, conflicts = git.merge(tip)
    if not merged:
        folded, fold_ground = _fold_merge_conflicts(
            git, conflicts)
        if folded:
            # The fold settled every conflicted path:
            # the merge completes in its own form, and
            # the composition proceeds over the merged
            # tree in the standing course below — the
            # chaining step re-derives the folded
            # baselines against the merged claims.
            if not git.commit_no_edit():
                git.abort_merge()
                restore()
                return {"acted": False,
                        "reason": "commit-refused",
                        "ground": "the folded merge could "
                                  "not be committed in the "
                                  "machinery checkout"}
        elif fold_ground:
            git.abort_merge()
            restore()
            return {"acted": False, "reason": "merge-conflict",
                    "ground": fold_ground}
        else:
            git.abort_merge()
            restore()
            return {"acted": False, "reason": "merge-conflict",
                    "ground": "the merge of the current main tip "
                              "conflicts on the work's own files: "
                              + ", ".join(conflicts)}
    merged_ref = git.rev_parse("HEAD")

    # The five functions over the merged tree. The
    # chaining step's raise pair is composed from the
    # board facts (GR #2932): the issue is the landing
    # PR itself — the growth's own record in the
    # served repo — under the act's standing reason.
    number = facts.get("number")
    carry_pair = (CHAINING_CARRY_REASON, f"#{number}") \
        if number else None
    ok, step, tail = steps(
        checkout, tip=tip, merge_base=merge_base,
        merged_ref=merged_ref, carry_pair=carry_pair)
    if not ok:
        restore()
        return {"acted": False, "reason": "function-refused",
                "ground": f"the {step} step refused: {tail}"}

    # Commit the composition in the act's form.
    git.add_all()
    message = _composition_message(tip, pre_head)
    if git.dirty():
        # The functions' outputs ride their own commit
        # over the merge (or over the head, where the
        # tip already stood contained).
        if not git.commit(message):
            restore()
            return {"acted": False,
                    "reason": "commit-refused",
                    "ground": "the composition commit refused "
                              "in the machinery checkout"}
    elif merged_ref != pre_head:
        # The merge commit alone is the composition:
        # it takes the act's form.
        rc, _, _ = _git(checkout, "commit", "--amend",
                        "-m", message)
        if rc != 0:
            restore()
            return {"acted": False,
                    "reason": "commit-refused",
                    "ground": "the composition commit refused "
                              "in the machinery checkout"}
    else:
        # Nothing moved: an empty composition commit
        # carries the marker, so the ground stands
        # readable on the head.
        rc, _, _ = _git(checkout, "commit", "--allow-empty",
                        "-m", message)
        if rc != 0:
            restore()
            return {"acted": False,
                    "reason": "commit-refused",
                    "ground": "the composition commit refused "
                              "in the machinery checkout"}
    new_head = git.rev_parse("HEAD")

    # The push: a re-composition is composed from the
    # pre-composition head, so it does not descend
    # from the composition it replaces — the push is
    # a force push held by a lease naming the judged
    # head, so a head that moved under the act (a
    # seat's own push) refuses the push itself, as
    # the landing act's merge names its judged head.
    expected = str(facts.get("head_sha") or "")
    rc, _, err = _git(
        checkout, "push",
        f"--force-with-lease=refs/heads/{head_ref}:{expected}",
        "origin", f"HEAD:refs/heads/{head_ref}")
    if rc != 0:
        restore()
        lines = [line for line in err.splitlines() if line.strip()]
        return {"acted": False, "reason": "push-refused",
                "error": lines[-1] if lines else "the push refused"}
    return {"acted": True, "new_head": new_head,
            "pre_head": pre_head}


