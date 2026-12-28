# The test ratio — the Author's target and the righting course

Status: record
Read when: test-ratio target and righting course

The record of the Author's test-ratio ruling (2026-12-26) and
the course it sets. It stands beside `design/prove_rules.yaml`:
the ruleset says what the prove umbrella runs; this record says
how much test mass the tree is to carry, and on what evidence
mass is cut or kept.

## The ruling

**The target is 0.2:1 test-to-product.** The figure is the
Author's own estimate, from her own repos, on the ground that
the professional sources are calibrated for large working
groups and are pretty much unnecessary for a single dev; the
literature's ranges describe large-team practice and do not
govern here. Her doctrine stands behind the number: "Tests
only count as functionality if they serve a justification."

The measured state at the ruling (whole-repo lines, the
research's cut — all `.py` files, a file counting as test if
it lives under a `tests/` directory or is named for tests):
GameRight **0.71:1** (158,225 test lines ÷ 222,254 product
lines), DepthDriver 0.78:1, WhatDwellsBelow 0.38:1. No
GameRight package stands near the target; the mass is evenly
spread, which is the diagnosis's shape — this is not one
suite's excess.

## The diagnosis — three one-way ratchets

The mass accumulated because every standing practice's
arithmetic runs toward more, recorded, and nothing has the
opposite tooth:

1. **Per-issue proof leaves tests permanently.** Prove is
   discharged by tests written for the issue in hand; every
   landed issue leaves its tests behind, and no standing act
   ever removes any. The suite's volume is the integral of
   the house's whole landed history.
2. **The size-cap machinery splits instead of reviewing.**
   When a test file crosses its cap, the standing cure is the
   split — same tests, more files, kits and facades around
   them. Across the restoration the test cases barely moved
   (+1.3%) while the containers multiplied several-fold: the
   machinery's acceptance was population-equal, and "or fewer
   tests" was never in its specification.
3. **Baselines bank the growth as legitimate.** Every
   over-cap increase is recorded as a raise in an append-only
   chain whose whole design assumes growth is legitimate and
   asks only that it be recorded. Test growth is thus ratified
   by the record system itself.

The evidence instrument is the **firing record**: every test
classified against the CI record by whether it has ever fired
with a true catch. The one mining the house has run
(DepthDriver's, DD #2661: 5,097 tests against 1,086 failed
runs) found 139 fired with a true catch (2.7%), 287 fired
environmentally only, and 4,671 never fired — while 4,591 of
the same tests carried individual written justifications, and
4,177 of those had never fired. A justification the record
cannot check is a stamp, not a filter. The record's own
caution stands with it: a never-fired test is a question, not
a verdict — deterrence and the gates' planted-defect proofs
earn in ways the firing record cannot see, and are kept and
counted separately on that ground, stated in one line per
family.

## The course

In the order it runs; each step prices the next.

1. **The firing record first** — GameRight's mining, run for
   its standing cases (GR #2025). No cut in this repo is
   derived before the record exists; without it, cuts are
   guesses.
2. **Mutation-sample the largest suites** — deliberate faults
   inserted and the suite re-run, sampled, converting
   "never fired" from a suspicion into a priced fact per
   suite: mutants a test kills were real checks; survivors
   mark code executed but not asserted.
3. **Cut never-fired families per family** — the
   classified-and-never-fired population first, decided per
   family, not per test: a family that cannot state its
   deterrence ground in one line is cut, and the firing
   record is re-mined after the cut to confirm no catch
   rate was lost.
   A family worth keeping but too costly for every change
   has a third disposition: it moves to the platform sweep
   ([prove-platform.md](prove-platform.md), GR #2291).
4. **A cap-hit triggers a value review before any split.**
   When a test file reaches its size cap, the next act is a
   review — the firing record plus a one-line justification
   per family — and only a family that passes it is split.
   This reverses ratchet 2 at its source.
5. **Baselines stop auto-banking test growth** — a raise
   record on a test file names the justification it banks.
   Source growth keeps the standing form; test growth
   carries the doctrine's burden, because test growth is
   the class the doctrine singles out.
6. **The suite's weight stands beside its record** — every
   suite-affecting landing reports its board-seconds delta,
   and the suite's total weight and its catch record stand
   on the same surface, so a test's cost and a test's value
   are read together, never apart.

What stands regardless of the course: every test with a
catch record (a bug that happened once is the highest-value
test ground there is), regression tests written at fix time,
the boundaries-and-contracts class (ingress, the MCP surface,
store round-trips, named refusals), the gates' planted-defect
proofs counted separately, and a thin broad layer of
end-to-end and fit checks that stand as product promises.
