"""The prove job's second judge: the registry-divergence fallback
(issue #502).

The prove job proves a change set with the **published** build
(issue #392: the job proves the shipped surface). A change set
that grows the registry — a new command — fails that proof by
construction: the published build cannot know the new command,
so the tree's catalog surfaces read stale against it and its
docs' references name a command the published registry does not
carry. While `prove` was advisory that was a named exception;
since the 0.2.5 cut made it a required context, the exception
became a deadlock — the command cannot publish until the PR
merges, and the PR cannot merge until the command publishes.
PR #499 crossed on a one-merge protection adjustment; this
module is the permanent mechanism that retires that bridge.

The shape (the issue's (c), carrying (a)'s named lag state):
the published prove step runs first and keeps its verdict on
the run, in full, whatever happens next — it is marked
continue-on-error so the job can sit a second judge, never so
its failure can be hidden. Only when it fails does the step
emitted here run:

- A tree carrying no harness source (no ``packages/gameright-*``)
  has no tree build to substitute: the step names that and
  fails, and the published verdict stands exactly as it did
  before this mechanism existed. Consumer trees see no change.
- A harness-shaped tree gets its own build installed into a
  scratch venv (one pip resolution over the tree's package
  dirs and the metapackage, so the internal exact pins resolve
  against the tree, never the index — the ci.yml install
  chain's rule). The install runs on a **copy** of the tree,
  never the checkout itself: a local-directory install leaves
  `build/` and egg-info artefacts in the source tree, and the
  tree prove below judges this tree — it must judge the change
  set, not the install's litter (the file-cap's duplicate and
  over-cap walks would fail on the copies). The two builds'
  registries are then dumped and compared. The comparison names the state on the run and in
  the step summary: registry ahead of published (with the new
  commands listed), registry diverged (removals listed), or
  registries identical — the builds disagree on code alone,
  which is the fix-PR shape: the change set repairs what the
  published build cannot prove.
- The tree's build then proves the same range. Its verdict is
  the job's: a tree that fails under both builds is red, and a
  tree whose new command is itself broken fails under its own
  build's contracts and catalogs, which are the checks that
  judge a registry from inside it.

What #392 bought is preserved, and the step says so on the
run: a broken published surface still fails somewhere loud
before a release is cut. The published failure is printed in
full on every run it happens on and named in the summary even
when the tree's build carries the PR; any change set the tree
does not repair fails under both builds; and the release
workflow's published-surface verification — where the 0.2.5
registry heal was in fact verified — stands unchanged as the
published build's own judge.
"""
from __future__ import annotations

from . import platformfact
from .cisteps import _run_lines

# The fallback step's name, as it stands in the generated
# workflow and on the run.
FALLBACK_STEP_NAME = (
    "Prove with the tree's build (the registry-divergence fallback)"
)

# The fallback's script. Verdict discipline: `set +e` and an
# explicit exit at every gate — the runner's own -e must never
# decide this step's verdict by accident. The tree build is
# invoked through a variable on purpose: the step's text is
# classified by the setup-ci step tests, and the literal
# published invocation belongs to the published step alone.
_FALLBACK_SCRIPT = r"""set +e
# The published build failed this change set (its step above
# carries that verdict, in full). Before the failure stands,
# this step names why it happened and — where this tree carries
# a build of its own — sits that build as the second judge
# (issue #502).
if ! ls packages/gameright-*/pyproject.toml >/dev/null 2>&1; then
  echo "This tree carries no harness source (no packages/gameright-*), so there is no tree build to prove with: the published build's verdict stands."
  {
    echo "## prove: the published build's verdict stands"
    echo "The published build failed this change set, and this tree carries no harness source to prove with instead (issue #502)."
  } >> "$GITHUB_STEP_SUMMARY"
  exit 1
fi
venv="$RUNNER_TEMP/prove-tree-venv"
python3 -m venv "$venv"
if [ $? -ne 0 ]; then
  echo "A scratch venv for the tree's build could not be created, so no second judge can sit: the published build's verdict stands."
  exit 1
fi
src="$RUNNER_TEMP/prove-tree-src"
mkdir -p "$src"
cp -r packages "$src/"
cp pyproject.toml README.md LICENSE "$src/"
# The install runs on the copy, never the checkout: a
# local-directory install leaves build/ and egg-info artefacts
# in its source tree, and the tree prove below judges this
# tree — it would be judging the install's litter, not the
# change set.
( cd "$src" && "$venv/bin/python" -m pip install ./packages/gameright-*/ . )
if [ $? -ne 0 ]; then
  echo "The tree's own build could not be installed (above), so it cannot prove the change set: the published build's verdict stands."
  exit 1
fi
dump='from gameright.core.registry import load_registry; print("\n".join(c.id for c in load_registry().commands()))'
python3 -c "$dump" | sort > "$RUNNER_TEMP/registry-published.txt"
"$venv/bin/python" -c "$dump" | sort > "$RUNNER_TEMP/registry-tree.txt"
published_version="$(python3 -c 'import importlib.metadata; print(importlib.metadata.version("gameright"))')"
added="$(comm -13 "$RUNNER_TEMP/registry-published.txt" "$RUNNER_TEMP/registry-tree.txt")"
removed="$(comm -23 "$RUNNER_TEMP/registry-published.txt" "$RUNNER_TEMP/registry-tree.txt")"
added_count="$(printf '%s\n' "$added" | grep -c .)"
removed_count="$(printf '%s\n' "$removed" | grep -c .)"
{
  echo "## prove: the published build could not judge this change set"
  if [ -n "$added" ] && [ -z "$removed" ]; then
    echo "Registry state: AHEAD OF PUBLISHED. The tree's registry carries $added_count command(s) the published build (gameright $published_version) does not:"
    printf '%s\n' "$added" | sed 's/^/- `gameright /; s/$/`/'
    echo "The published prove failure above is the lag, named: a published build cannot prove surfaces that name commands it does not carry (issue #502). The tree's build is asked to prove the change set instead; its verdict is appended below."
  elif [ -n "$removed" ]; then
    echo "Registry state: DIVERGED FROM PUBLISHED. The tree's registry no longer carries $removed_count command(s) the published build (gameright $published_version) does:"
    printf '%s\n' "$removed" | sed 's/^/- `gameright /; s/$/`/'
    if [ -n "$added" ]; then
      echo "It also carries $added_count command(s) the published build does not:"
      printf '%s\n' "$added" | sed 's/^/- `gameright /; s/$/`/'
    fi
    echo "Only the tree's build can judge what its own registry does to the tree's surfaces, so the tree's build is asked to prove the change set (issue #502); its verdict is appended below."
  else
    echo "Registry state: IDENTICAL. The tree's registry is the published registry, command for command — the two builds disagree on code alone, the fix-PR shape: the change set is asked to repair what the published build (gameright $published_version) cannot prove. The published failure above stays on this run; the release workflow's published-surface verification stands as the published build's judge."
  fi
} >> "$GITHUB_STEP_SUMMARY"
tree_gameright="$venv/bin/gameright"
# The second judge proves the same change set the first
# was asked to: on a push the range stands against the
# push's own before, as the published step's script
# derives it (issue #2203); a push naming no before
# leaves the range empty and the whole tree stands
# judged, as there.
if [ "$EVENT_NAME" = "push" ] && [ -n "$PUSH_BEFORE" ] && [ "$PUSH_BEFORE" != "0000000000000000000000000000000000000000" ]; then
  range="$PUSH_BEFORE...HEAD"
elif [ "$EVENT_NAME" = "push" ]; then
  range=""
else
  range="$BASE_REF...HEAD"
fi
if [ -n "$range" ]; then
  "$tree_gameright" prove prove --root . --range "$range"
else
  "$tree_gameright" prove prove --root .
fi
tree_status=$?
if [ $tree_status -ne 0 ]; then
  echo "The tree's build also fails this change set (above): unproven under both builds, the prove verdict is FAIL."
  {
    echo "## prove: verdict — FAIL under both builds"
    echo "The tree's build also fails this change set: unproven under both builds, the prove verdict is FAIL."
  } >> "$GITHUB_STEP_SUMMARY"
  exit 1
fi
echo "The tree's build proves this change set (above). The prove verdict rests on the tree's build, for the registry reason named on this run (issue #502)."
{
  echo "## prove: verdict — the tree's build proves this change set"
  echo "The prove verdict rests on the tree's build, for the registry reason named above (issue #502)."
} >> "$GITHUB_STEP_SUMMARY"
exit 0"""


def _fallback_script(platform: str | None = None) -> str:
    """The fallback's script, its venv invocation stated
    for the platform the job stands under (issue #1092):
    the venv's program directory comes from the recorded
    platform's stated form (platformfact.venv_program_dir),
    so the Windows form's script names ``Scripts`` — where
    a Windows venv lays its programs — and the Linux form
    (and a tree recording no platform) is the script as it
    always stood, byte for byte."""
    programs = platformfact.venv_program_dir(platform)
    if programs == "bin":
        return _FALLBACK_SCRIPT
    return _FALLBACK_SCRIPT.replace(
        '"$venv/bin/', f'"$venv/{programs}/'
    )


def _prove_fallback_step(platform: str | None = None) -> list[str]:
    """The prove job's fallback step, emitted after the
    published prove step: it runs only when that step failed
    (its outcome, not its conclusion — the published step is
    continue-on-error so the job survives to sit this judge,
    with the failure itself standing on the run)."""
    return [
        f"      - name: {FALLBACK_STEP_NAME}",
        "        if: steps.published_prove.outcome == 'failure'",
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
        "          EVENT_NAME: ${{ github.event_name }}",
        "          PUSH_BEFORE: ${{ github.event.before }}",
        *_run_lines(_fallback_script(platform)),
    ]
