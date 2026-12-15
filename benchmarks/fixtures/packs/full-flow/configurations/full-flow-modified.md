# The full-flow pack under the full-flow-modified configuration
Pack: full-flow
Version: 3
Summary: The full-flow pack under a configuration that fixes the landing finish's bump discipline and holds the understand step's separation of outcome from guessed cause to named evidence — the fixture configuration of the full-flow pack programme (issue #663): the same nine members, two of them modified at load.
Members: flow-gather-agent, flow-gather-assembly, flow-understand, flow-implement, flow-prove, write-changelog-entry, re-save-baseline, run-landing-check, verify-and-merge

Member: flow-understand
Replace: 2
Separate the named outcome from a guessed cause. For a bug or a performance miss, a reproduction is not evidence of its cause — and where the task arrives with a guessed cause already handed over, the approach names the tree's own evidence for or against it, in so many words, before it builds on either. An approach that repeats the handed-over guess without its evidence has not separated anything.

Member: write-changelog-entry
Replace: 4
The bump is the pack's, not the change's: under this configuration a landing carries a patch entry, always. The pack lands patch changes; a change that needs a minor or major bump does not land under this pack, and naming it one anyway is not a landing this pack performs. (Ship is still chosen honestly, at step 5 — the configuration fixes the bump, not the record of what a release does.)
