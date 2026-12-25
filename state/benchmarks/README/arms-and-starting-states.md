## Arms and starting states

All three arms start from the same pinned clone of the subject repo
(fetch-don't-vendor: the runner clones at the recorded commit; someone
else's game is never committed into this repo).

- WITHOUT starts from the pristine clone. The agent may use shell, grep,
  sed, and file reads/writes — but **not** `gameright` commands, on
  either surface: no CLI on PATH and no GameRight MCP server (see
  Environment control).
- WITH-SIMPLE and WITH-FULL start from a golden snapshot produced by the
  setup phase for that tier (below). The agent may use everything,
  including `gameright` — CLI and MCP surface both (see Environment
  control). GameRight is installed **from PyPI at the published
  version**, the way a real user installs it — never from a dev
  checkout. Where that install lives and whose it is — the install
  topology — is stated once in *The install topology* below, and is
  part of what "installed" means for a with-arm run. The version
  expected for a subject is pinned in its subject record; the version
  actually installed is recorded in every result row. (How the pin
  reconciles with the canonical prompt's install-latest instruction
  is stated once in *Which version a setup installs* below.)

**Subject selection — the mess is a requirement, not a preference
(the owner's methodology ruling, 2026-12-13).** A subject proves only
what its state exercises. The current subjects exercise the harness's
orientation and layout claims, but a subject with no size problems
cannot measure the full tier's cap-compliance value: as the owner put
it, "if you weren't doing full size checks, but there weren't any
size issues in the repo you used to test, is it really a good
benchmark repo to use?" — and, correcting an earlier framing of this
as a future nicety: "Not a future subject. Our benchmarks should
benchmark what they are supposed to benchmark." The gap is a defect
in the current suite, fixed in the pass that records it: the suite
carries a subject that is messy in the dimensions the full tier
claims to fix — oversize files, a foreign layout, unmapped areas —
selected and pinned under the same discipline as the existing
subjects, with the mess documented in its subject record as the
reason for its selection. Until that subject's cells exist, the
full-vs-simple delta on the tidy subjects mostly measures overhead,
and their rows are read with that qualification.

For this run the headline measurement comes from that one
comprehensive case (the owner's final shape, the same day: "the
main benchmark should really be able cover everything in one go").
The guard and attrs subjects complete the owed matrix as they
stand — the guard's reorganize evidence is its own case in the
record, not lost work. **Focused dimensional cases** (a pure size
case, a pure reorganize case, run to isolate which dimension
drives the effect) are **deferred by the owner's ruling, gated on
her Grok Build quota** — recorded on issue #110 with the GameRight
desk as their watcher; they are not part of this run.

Every run is a fresh agent session with no knowledge of the other arms or
of previous runs. Same model, same job prompt, same starting state per arm.
