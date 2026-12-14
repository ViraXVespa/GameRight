# Job card: boot-context battery (attrs)

The job every agent session starts with: orient on an unfamiliar
tree well enough to answer factual questions about it. The battery
is five fixed orientation questions about the adopted attrs tree
(`job-prompt-a.txt`, byte-identical in every run; each run row
records its SHA-256). There is one prompt, not an A/B pair — the
battery's wording is not the variable under study; the arm is.

## Starting state

Both arms run in the standing adopted tree itself
(`benchmarks/work/attrs-boot/adopted`, adopted HEAD `325ac17` —
see `subject.md`). This battery has no prepare step and no
per-cell copy: a cell is dispatched in place into the adopted
tree, in both arms. The battery forbids file changes, so the
starting state is self-guarding as long as it is checked: before
each cell the hub verifies the tree still matches its adopted
state (the adopted checkout's version-control status against
HEAD `325ac17`, the harness's own `_logs/` residue excepted);
any change a cell made is recorded as that cell's drift (see
Scoring), and a tree found changed is restored to the adopted
HEAD before the next cell is dispatched, so every cell starts
from the same state.

## The arms

- **without** — the adopted tree, plain shell/file tools only.
  No `gameright` command is reachable (verified: the CLI is not
  on PATH in the run environment) and none may be invoked.
- **with-boot** — the same tree, with GameRight installed from
  PyPI at the recorded version (generic toolsets: core, doc,
  look, prove) — the run's own install: this battery has no
  setup session, so the hub installs the version this subject's
  record pins for the run into the run environment as
  environment preparation (suite README, *The setup phase*, *The
  install when a setup stands*), verified before
  the prompt is given with `runner.py check-env --subject attrs-boot --arm with-boot`.
  The agent boots
  its orientation from the harness
  — `look context` first — and uses GameRight commands as its
  primary route to the answers; plain file reads only to confirm
  what a command surfaced. The MCP surface follows the suite's
  environment rules: with-boot rows record `env_mcp: verified`
  when the server is attached under the suite's corrected bar
  (tools discoverable in the session's MCP catalog, a dispatched
  call round-tripped, the attach mechanism named on the row);
  in a runtime with no MCP attach mechanism at all, with-boot
  rows record `env_mcp: unavailable` (†) and measure the CLI
  surface only.

## Scoring

Correctness first, against the fixed key held in scorer-side
custody (#483): the key is scorer-side data — it lives in the
custody home committed to this repo
(`benchmarks/work/scorer-custody/`; suite README, *Scoring
keys*), is not part of the job prompt, and is never placed in a
tree
a run session is dispatched into; the hub reads it from custody
when scoring. (`checks/answers.md` carries the questions and the
custody note.) A run **succeeds** only at 5/5;
the fraction is recorded in the row's notes either way. Token
figures (input/output split, summed by `agent_id` from the
runtime's per-agent usage records) are reported per run and as
medians; a cheaper run that answers wrong is a failed run, not
a saving.

## Provenance per run

Agent id, model, GameRight version installed, prompt SHA-256,
verified environment (`env_cli`, `env_mcp`), date, the adopted
tree's location, and drift (any work beyond answering the five
questions — the battery forbids file changes, so any change is
drift by definition). Rows are recorded as `--battery
boot-context --prompt a`; the prompt's SHA-256 is
`130e8fb816420d43d3e2d437bf59835f9f770b7adb3e0ee6b6ef8114ec64c983`
(the value the recorded rows carry — verify any copy of
`job-prompt-a.txt` against it before dispatching).
