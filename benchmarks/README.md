# GameRight token-efficiency benchmarks

GameRight's headline claim is that an agent working **with** the harness spends
fewer tokens than the same agent working with plain shell/grep/file tools.
This suite is the honest, repeatable test of that claim: the same job, on the
same real codebase, run under three arms —

- **WITHOUT** — a pristine clone of the subject repo, plain tools only.
- **WITH-SIMPLE** — the same clone after a *simple* GameRight adoption
  (incremental, no restructuring).
- **WITH-FULL** — the same clone after a *full* GameRight adoption (opt-in
  restructuring into GameRight's layout, for full savings).

The working hypothesis — stated as a hypothesis, not a conclusion — is that
full adoption costs more up front than simple adoption and saves more per
job. This benchmark exists to test whether that is true. It is equally
possible that simple adoption captures most of the savings, or that on a
given job the harness does not pay for itself at all; the suite reports
whatever the runs show.

Nothing in this directory is shipped in the GameRight packages. It is repo
tooling: subjects, checks, a runner, and the results record.

## The measurement source

Token counts come from Muse's own per-agent usage records. Every agent
session is recorded in the `agent.agent_message_token_usage` table
(`agent_id`, `message_id`, `input_tokens`, `output_tokens`); summing one
benchmark agent's rows by its `agent_id` gives that run's totals.

Semantics, stated once and used everywhere:

- **Input tokens** = the total tokens processed across the session,
  including context re-reads on each turn. This is the standard
  session-consumption figure, and the fair one: every arm is measured
  identically.
- **Output tokens** = the tokens the agent generated.
- **Headline = input + output**, with the split always reported alongside.

The hub retrieves the numbers by `agent_id` after each trial completes and
records them with `runner/record.py`. The suite's scripts never query the
database themselves; the numbers are passed in as recorded facts.

Also recorded per run: tool calls, turns, success (binary, by the subject's
own check — a failed job counts as failed regardless of tokens), the agent
and model ids, the GameRight version in play, the job prompt's SHA-256,
any drift observed (see Prompt discipline), and the date.

## Arms and starting states

All three arms start from the same pinned clone of the subject repo
(fetch-don't-vendor: the runner clones at the recorded commit; someone
else's game is never committed into this repo).

- WITHOUT starts from the pristine clone. The agent may use shell, grep,
  sed, and file reads/writes — but **not** `gameright` commands. The trial
  environment must not have `gameright` on PATH for this arm.
- WITH-SIMPLE and WITH-FULL start from a golden snapshot produced by the
  setup phase for that tier (below). The agent may use everything,
  including `gameright`. GameRight is installed **from PyPI at the
  published version**, the way a real user installs it — never from a dev
  checkout. The version expected for a subject is pinned in its subject
  record; the version actually installed is recorded in every result row.

Every run is a fresh agent session with no knowledge of the other arms or
of previous runs. Same model, same job prompt, same starting state per arm.

## Prompt discipline

Job prompts are written to prevent task drift. Each subject's job prompt
(in its `job-prompt.txt`, quoted by its job card) states **one** concrete
deliverable, its explicit in-scope and out-of-scope boundaries, and the
mechanical success condition the run will be judged by — no open-ended
wording ("improve", "polish", "enhance") that invites interpretation.
The prompt text is **byte-identical in every arm and every run** (it
names a fixed run-tree path, which is why the runner's default prepare
destination is fixed), and its SHA-256 is recorded in every run row, so
a revised prompt can never silently change what is being measured. The
same discipline applies to the setup prompt, whose text is the published
canonical prompt, hash-recorded per setup row.

**Drift is recorded, not scored.** Each run row carries a `drift` field:
`none`, or a short description of work the agent performed outside the
job's stated scope, noted by the hub when recording the row. Scoring
stays with the mechanical check — a drifted run that passes still
passes — but the drift stays visible in the data (the summary lists
drifted runs) rather than being silently averaged in.

## The setup phase (a measured cost, per tier)

Adoption is real work, so the benchmark charges for it. For each tier, a
**setup agent** configures one pristine clone, and that session's token
usage (same source, summed by its `agent_id`) is recorded as the tier's
**setup cost** — a one-time cost per project.

The setup agent receives **exactly the canonical copy/paste "Try it in
your game!" prompt** published with GameRight's adoption guide (README +
`docs/adopting` page) at the pinned GameRight version, plus the target repo
path — nothing more. No hub-side coaching, no extra instructions: the
measured setup is the one a real user gets. The tier (simple/full) is the
choice the canonical prompt itself offers, selected for the tier being
measured.

Provenance: each setup result row records the GameRight version and the
SHA-256 of the exact prompt text used, so a later revision of the
published prompt cannot silently change what is being measured. (The full
prompt text is also kept with the setup record in the benchmark work
area.)

After a setup session completes, the runner snapshots its tree as that
tier's golden starting state (`runner.py snapshot-setup`). The suite's
`setup-manifest.md` is the yardstick the hub uses to verify a snapshot is
complete — it is **never** given to the setup agent.

Dependency: setup trials wait for the GameRight release that carries the
canonical prompt and adoption guide (0.1.1). Until it is published, the
suite is complete but unrun — which is why the results record starts
empty.

## Running trials (the procedure)

1. **Prepare.** `runner/runner.py clone` fetches the subject at its pinned
   commit. For job runs: `runner.py prepare --arm without` makes a fresh
   pristine copy; `--arm with-simple` / `--arm with-full` copies the
   tier's golden snapshot.
2. **Setup (once per tier).** On a fresh clone, dispatch a fresh agent
   with the canonical prompt verbatim + the repo path; it installs
   GameRight from PyPI and configures the project. Record the row
   (`record.py add --kind setup ...`), then snapshot the tree as the
   tier's golden state.
3. **Job runs.** For each run: prepare the arm's starting state (the
   runner's default destination is the fixed run-tree path the job
   prompt names), dispatch a fresh agent with the subject's job prompt
   verbatim, let it finish, then run the subject's check
   (`checks/check.sh <tree>`) for the binary success verdict. Record the
   row (`record.py add --kind run ...`) with the usage summed by
   `agent_id`, the job prompt's SHA-256, and the run's drift observation
   (`--drift none` or a short description of any out-of-scope work).
4. **Report.** `record.py render` regenerates `results/SUMMARY.md` from
   `results/results.jsonl`. The hub commits updated results; numbers are
   never edited by hand.

Steps that need an agent runtime (dispatching the setup and job agents,
reading their usage rows) are hub steps by design — the runner automates
the mechanics (clone, reset, snapshot, check, record, render) and does
not pretend to automate the rest.

## Aggregation and the payback estimate

- A subject's headline numbers are **medians across at least 3 runs per
  arm**. Fewer runs are reported as preliminary, with the run count shown.
- **Savings per job** for a tier = WITHOUT median − that tier's median
  (successful runs; failed runs count in the success rate, never in a
  median that would flatter them — a tier whose runs mostly fail has no
  savings claim, whatever its tokens).
- **Break-even repetitions** for a tier = setup cost ÷ savings per job.
  This is an **estimate, not a promise**: it assumes savings stay roughly
  constant per similar job, which real work will violate in both
  directions. If savings are zero or negative, the summary says so —
  "no payback at current savings" — rather than printing a number.

## Confounds, named plainly

- **One repo + one job is an anecdote generator.** Results from the first
  subject say something about that repo and that job. They generalize
  only as more subjects and jobs are added; the suite is structured so
  adding one is a new folder under `subjects/`, not a redesign.
- **Agent variance is large.** A single run per arm proves nothing;
  hence medians over ≥3 runs, and success rates beside every token figure.
- **Prompt sensitivity.** The job prompt is fixed and published with the
  subject; a different phrasing could move both arms. The setup prompt is
  the published canonical prompt, hash-recorded per setup row.
- **The setup cost is itself one agent session per tier** and carries the
  same variance; if several setup sessions are ever run for a tier, the
  summary uses their median.
- **Input tokens include context re-reads**, so longer sessions compound.
  That is the honest consumption figure, and it is identical across arms.
- **The with-arms' advantage includes the setup's artifacts** (routes,
  code map, changelog scaffolding). That is the point of the harness —
  and its cost is charged openly through the payback estimate rather
  than hidden.
- **Environment parity matters**: same machine class, same model, same
  harness for every arm of a trial batch. The WITHOUT arm must genuinely
  lack `gameright` on PATH; a contaminated arm invalidates the batch.
- **Subject seams are recorded, not smoothed over.** Each subject record
  names the places where the subject and the harness do not fit cleanly
  (layout assumptions, parser limits), because those seams are part of
  what a real adopter would hit.

## Layout

```
benchmarks/
  README.md                  — this protocol
  subjects/<subject-id>/
    subject.md               — repo, pinned commit, license, why picked, seams
    job.md                   — the job card: contract, check, calibration
    job-prompt.txt           — the exact job prompt, byte-identical per run
    setup-prompt.md          — how the canonical setup prompt is sourced
    setup-manifest.md        — the yardstick for verifying a setup snapshot
    checks/                  — the mechanical success check + its fixtures
  runner/
    runner.py                — clone / prepare / snapshot-setup / verify
    record.py                — append result rows; render the summary
  results/
    results.jsonl            — the results record (starts empty)
    SUMMARY.md               — the rendered summary (starts "no runs yet")
```
