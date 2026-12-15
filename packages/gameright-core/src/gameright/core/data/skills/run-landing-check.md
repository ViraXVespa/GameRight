# Running a tree's landing check
Skill: run-landing-check
Version: 1
Applies when: a tree that declares landing checks must be judged before work lands — a PR is about to open, a change is handed over, or a desk asks whether the tree's own preventable checks pass
Summary: Run the tree's declared landing checks with `gameright status landing-check`, read the verdict's RESULT state, and report it with each miss's named defect and declared fix and the run's provenance.
Routes: local, cloud

The gate judges only what the tree declares; tests are not landing checks and this verdict says nothing about them. Report the verdict the gate rendered — never a pass it did not.

1. Find the declaration: `design/landing.yaml` by default; `design/status.yaml` may name another path under `landing:`, and `--config PATH` names one directly. No declaration anywhere is an honest absence, not a failed check: the gate answers `RESULT FAIL error=no-declaration` and renders no verdict — report the tree as not adopted, never as passed.
2. Read the declaration and `design/status.yaml` before running. The declaration's entries are the check set, in run order; the requester is the profile the tree's status config declares for this work (the coordination tree's is `hub`) — pass it as `--requester`. The default requester reads the default profile, which may not be the profile the tree judges itself by.
3. Run it: `gameright status landing-check --root <tree> --requester <profile>`, with the tree's own GameRight install. The gate executes the declared commands in the tree, so it is a local surface only — never through MCP. Every entry runs, even past a miss.
4. Read the RESULT line, not the prose around it. `state=clear` is the only pass. `state=missed`: each missed entry prints its declaration's `fix:` text verbatim, then the tail of its own output — report the fix and the defect the tail names, per entry. `state=defective`: an entry was unrunnable (its command could not start, or it timed out) or the declaration is malformed — name which; a declaration whose values wrap refuses with the single-line remedy on the refusal, and the remedy is reported verbatim, not worked around.
5. Report the verdict with its provenance: the RESULT state and counts, the declaration path and the tree from the provenance line, every miss's defect and declared fix, and the boundary — the gate ran the preventable checks the declaration names, and says nothing about tests.
