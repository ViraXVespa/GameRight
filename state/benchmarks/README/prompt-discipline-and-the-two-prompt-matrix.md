## Prompt discipline — and the two-prompt matrix

Job prompts are written to prevent task drift. Each subject ships **two**
fixed prompts for the same underlying job, run across all three arms:

- **Prompt A — direct.** One concrete deliverable, explicit in-scope and
  out-of-scope boundaries, and the mechanical success condition stated
  in the prompt itself — no open-ended wording ("improve", "polish",
  "enhance") that invites interpretation.
- **Prompt B — loose.** The same job worded the way a real user casually
  would: conversational, no scope lists, no stated judging terms. The
  looseness is in the wording, not in what's checkable — every fact the
  check asserts is still stated, the expected end state is identical,
  and the same mechanical check judges both prompts.

Both texts live in the subject's `job-prompt-a.txt` / `job-prompt-b.txt`,
are **byte-identical in every run of their kind** (they name a fixed
run-tree path, which is why the runner's default prepare destination is
fixed), and each run row records which prompt ran and its SHA-256 — a
revised prompt can never silently change what is being measured. The
same discipline applies to the setup prompt, whose text is the published
canonical prompt, hash-recorded per setup row.

Results are reported **per prompt, never blended**: the comparison the
suite exists to surface includes whether the harness's advantage holds,
grows, or shrinks under loose prompting, and whether drift differs by
arm under B.

**Drift is recorded, not scored.** Each run row carries a `drift` field:
`none`, or a short description of work the agent performed outside the
job's stated scope, noted by the hub when recording the row. Scoring
stays with the mechanical check — a drifted run that passes still
passes — but the drift stays visible in the data (the summary lists
drifted runs per prompt) rather than being silently averaged in. Drift
matters most under prompt B; it is recorded for A runs too.
