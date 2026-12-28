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
"""
import subprocess
import sys
from pathlib import Path

from .compose import COMPOSITION_SUBJECT
from .git import Git
from .landingboard import _gh_json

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




def default_board(repo: str, pr: int) -> dict:
    """The production board read for the composition
    judgment: the PR's state, its draft standing, its
    arming (the auto-merge read), and its head and
    base refs with their standing shas — every leg
    the judgment reads, from the board at act time."""
    pr_obj = _gh_json(f"repos/{repo}/pulls/{int(pr)}")
    head = pr_obj.get("head") or {}
    base = pr_obj.get("base") or {}
    return {
        "number": int(pr),
        "state": pr_obj.get("state") or "",
        "draft": bool(pr_obj.get("draft")),
        "armed": pr_obj.get("auto_merge") is not None,
        "head_ref": head.get("ref") or "",
        "head_sha": head.get("sha") or "",
        "base_ref": base.get("ref") or "main",
        "tip_sha": base.get("sha") or "",
    }


def default_record(repo: str, pr: int, text: str) -> bool:
    """Post the act's statement on the PR's face,
    through the caller's GitHub access."""
    posted = _gh_json(
        f"repos/{repo}/issues/{int(pr)}/comments",
        method="POST", fields={"body": text})
    return bool(posted.get("id"))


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


def run_steps(checkout, *, tip: str, merge_base: str,
              merged_ref: str) -> tuple[bool, str, str]:
    """The five functions in standing order over the
    merged tree. Returns (ok, the step that held, its
    tail) — a step's nonzero answer refuses the
    composition with that step's own words standing
    as the ground."""
    gameright = _gameright()
    python = sys.executable
    steps = [
        (STEP_CHANGELOG,
         [gameright, "doc", "changelog", "land", "--merged"]),
        (STEP_CHAINING,
         [gameright, "prove", "baselines", "--save",
          "--landing-with", merged_ref]),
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
        git.abort_merge()
        restore()
        return {"acted": False, "reason": "merge-conflict",
                "ground": "the merge of the current main tip "
                          "conflicts on the work's own files: "
                          + ", ".join(conflicts)}
    merged_ref = git.rev_parse("HEAD")

    # The five functions over the merged tree.
    ok, step, tail = steps(
        checkout, tip=tip, merge_base=merge_base,
        merged_ref=merged_ref)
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


