# The platform sweep

Status: current plan  
Read when: the platform sweep's design — what it holds, how it runs, and how tests move into it  
Code: `packages/gameright-prove/src/gameright/prove/platformcases/`, `packages/gameright-core/src/gameright/core/platformtests.py` (code-map: `prove cases`, `gameright-core`)

The platform sweep (GR #2291) is the verification that runs outside the per-change prove path, on Linux, Windows and macOS. It holds two kinds of proof: behaviour that depends on the operating system, and expensive test families that cost every change minutes and CPU without earning that place.

## The settled form

Vira's choices, 2026-12-27:

- **One runner, each tree's own cases.** `gameright prove platform` is the one runner. Each tree declares its cases in `design/platform_cases.yaml`.
- **On demand.** A sweep starts when someone asks for it. A schedule may be added later.
- **Known failures stay visible.** A case for an unfixed defect names the defect's issue. While that issue is open the failure reports as KNOWN. Once it is closed the case must pass.
- **Migration is the main use.** The sweep is the home for tests that eat minutes and CPU cycles in the per-change suites.

## The rules

- **Scope is stated per platform.** The declaration's `scope` says what the sweep covers on each of linux, windows and macos. No parity is assumed.
- **A moved module leaves the per-change runs.** A test module listed under a case's `tests:` stays where it is, and the suite runners (`suiterun`, `suiteshard`, `prove affected-tests --run`, `prove selftests`) skip it. A tree with its own runner skips the same list.
- **Modules move whole.** A suite module is held by exactly one case.
- **Every case states its claim.** `why:` is required.
- **A missing program is not a pass.** A case's `needs:` programs must stand, or the case is UNRUNNABLE and the sweep fails.
- **The umbrella never runs these cases.** `prove prove` and the per-change CI do not read them as work.

## Moving a family

A family moves when it is expensive and has no true catch in the firing record, or when what it proves is platform behaviour. Families with a true catch stay on the per-change path. The migration disposition joins keep and cut in the test-ratio course ([test-ratio.md](test-ratio.md)).

## The three-platform run

A Grok Build agent starts one worker on each of the three OS images. Each worker installs the tree and runs `gameright prove platform --out <file>`. The agent reports one result per tree and platform from those files.
