## The claims sweep: `gameright status claims-sweep` and `gameright status claims-event`

The claim act performs one act on one issue; the sweep is
the board-side half that keeps the whole board reconciled
to the ledger (issue #837) — the coupled successor to
DepthDriver's local `tools/claims.py`, whose behaviours
are the census this surface covers. Both commands judge
every act through the ledger itself, the same read
`claims-check` verifies, so the sweep can never disagree
with the gate about what an issue needs. A tree carrying
the sweep's settings file, `.github/claims-sweep.yml`,
earns the generated workflow from `setup ci`
(`.github/workflows/gameright-claims-sweep.yml`: an event
job and an hourly sweep job under one concurrency group);
the settings' one honoured key is `label` — the claim
label, `claimed` by default — and a malformed file
refuses in plain words.

`claims-sweep` walks the repo's open issues, plus the
claim label's standing set in any state, and performs
three acts:

- **Label reconciliation** — the `claimed` label stands
  exactly where a live claim stands: applied where a
  live claim stands without it (a hand-posted claim's
  missing half — the claim act performs its own label,
  so this completes claims the tool did not post), and
  removed where it stands with no live claim: a lapsed
  or released hold, an issue carrying no claim at all,
  and a closed issue still wearing it — the fossil the
  ledger cannot see, because it reads open issues.
- **Lapse naming** — a claim the ledger reads lapsed,
  on an issue no live claim holds, gets its pool return
  named on the issue: one comment per hold, naming the
  holder, the scope, the last activity, and the hold's
  referencing PRs as the continuation point. The label
  comes off in the same pass.
- **Collision naming** — an issue the ledger reads in
  collision gets the collision named on the issue, both
  claimants named and the first claim standing (§3),
  once per formation; when a named collision no longer
  stands, the naming lifts with a comment of its own. A
  changed pair is a new formation and is named again.

`claims-event` is the same per-issue pass aimed by one
event — it reads the event payload the runner hands it
(`GITHUB_EVENT_PATH` / `GITHUB_EVENT_NAME`) and acts
only on events that can change claim state: a
well-formed `/claim` block posted (the label half
ensured; a collision the posting forms named in the
same handling), a well-formed `/release` block posted
(the label reconciled), an issue closed (the label
removed if it stands). Anything else — a plain comment,
a malformed block, a bot's comment, a comment on a pull
request, an unhandled event — performs no act, and the
run's outcome says why.

State lives on the board: the label, and hidden markers
inside the sweep's own comments. Only the sweep's own
(bot) comments count as its state — a quoted marker in
a person's comment is prose — and the marked comments
stand outside the ledger's activity computation
entirely: a lapse note is machinery, not a progress
note, and counted as activity it would revive the very
hold it names as lapsed. A repeat pass over an
unchanged board changes nothing; `--dry-run` prints
the pass and changes nothing at all. A repo whose
claims mode is `off` is named off, and nothing is swept
there. The commands read and act through the GitHub API
with the run's token (`GITHUB_TOKEN`, else `GH_TOKEN`);
the repo is `--repo` or `GITHUB_REPOSITORY`. Both are
writes, and MCP classifies them so.

**On an assignment-form board** the sweep reconciles
the other carriage: the assignment stands exactly where
a live derived hold stands — set where a live hold
lacks it, cleared where it stands with no live hold:
the lapsed residue, the unrecorded hand-set
assignment, and the closed issue's fossil. The retired
`claimed` / `active` pair comes off wherever it stands —
the migration of standing claims is the sweep's own act,
performed by its first pass on the board. No comment is
posted on this form: lapse and collision naming retire
there, and the ledger's lines are the record. The event
handler reacts to the issue's `assigned`, `unassigned`
and `closed` events and reads no comment grammar. A
sweep whose claims read cannot be read refuses by name
before any act — it never reconciles blind.
