## The sweep: `gameright status pr-sweep`

Where `pr-verify` judges one PR from handed reads, the
sweep (issue #838) walks a repo's open PRs itself and
acts on the ones that cannot verify themselves. It is
the in-repo successor to DepthDriver's local
`tools/pr_sweep.py` — one of the placeholders the
homebrew census stated — shipped in coupled
form: the command, plus the generated workflow that
runs it (a tree carrying the sweep's settings file,
`.github/pr-sweep.yml`, earns
`.github/workflows/gameright-pr-sweep.yml` from
`setup ci`: an hourly schedule and manual dispatch —
triggers no commit message can suppress).

Two legs, and a second axis beside them, carried over
from the placeholder's proven design. A non-draft
head at **zero check runs past the grace window**
blocks, whatever the cause: a suppression directive
in a head commit's message suppresses every workflow
run for the push, and the suppressed PR still reads
MERGEABLE/CLEAN. The second leg names the cause when
the message is it: the head commit's message is
scanned for a CI-suppression directive, matched
structurally — the directive forms are assembled
from fragments at runtime, so the literal directive
stands nowhere in the tool, its tests, or any tree
carrying the guard. A finding posts a named block
comment and applies the block label (a hard stop for
merging); the block lifts when a later head's check
runs judge settled and green under the same union
verdict `pr-verify` derives (issue #865) — each
head's whole check-run read is judged per check
suite, a settled failure dominating a disagreeing
green, so a green run set aside beside a failure
never lifts the block, and a judged run still in
flight holds it as a wait. The cure axis reads head
movement: a conflicted (or zero-runs past grace)
non-draft head that has not moved within the cure
window is named **cure-ready** — its head's last
movement time on its face, the cure label on the PR —
for a cure worker under the standing claim machinery;
the sweep states and dispatches nothing itself,
and the naming lifts when the head moves or the
stall clears.

State lives on the PR itself: the labels, and hidden
markers inside the sweep's own comments — only its
own (bot) comments count, so a repeat pass over an
unchanged head changes nothing, and a label standing
without the sweep's comment under it is a person's
act, never the sweep's to lift. Settings stand in
`.github/pr-sweep.yml` (the block and cure labels,
the grace and cure windows); a tree without the file
sweeps under the defaults. The sweep reads and acts
through the GitHub API with the run's token
(`GITHUB_TOKEN`, else `GH_TOKEN`); the repo is
`--repo` or `GITHUB_REPOSITORY`. `--dry-run` prints
the pass and changes nothing. Over MCP it classifies
as a **write**.
