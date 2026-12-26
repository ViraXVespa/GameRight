"""The §13 item 1 settlement measurement (GR #969): journal store,
publish authentication, live reads — the confirming measurement for
the settlement the spine recorded in skeleton form in the build's
first act (GR #952).

Run directly (not a test):

    python tests/measure_s13_settlement.py [scratch-dir]

The stated form this harness executes stands on GR #969's face,
posted before any number was taken. In outline:

- **Shapes are real.** Events are derived by the adapters of record
  (the GitHub webhook deriver over the adapter tests' own fixture
  payloads, the GPU queue differ over scripted queue states, the
  runtime adapter's reported emissions). Volume runs re-key those
  derivations — same shapes, distinct identities — because a year
  of real movement does not exist yet to append.
- **Leg 1** appends to plateaus of 5,000 / 30,000 / 100,000 events
  (300/day stated) in the settled store, and 5,000 / 30,000 in
  the rejected alternative, measuring append curves, tail, replay,
  verify, and windowed reads at each plateau; then concurrent
  ingress at the store level (two processes; distinct events, then
  the same events from both).
- **Leg 2** serves the committed publish endpoint and runs the
  attack cases stated on #969, each against its expected
  outcome, with the journal's count as evidence.
- **Leg 3** probes the built endpoint for the demo page's live-read
  contract (#962 -> #952), then measures a prototype serving read
  bound to that contract against the same journal file the endpoint
  writes: publish->visible latency over 50 trials, and feed-build
  cost per stated window at the plateaus.

Everything lands in a scratch directory; the printed report and
``results.json`` there are the measurement's record.
"""

from __future__ import annotations
from __future__ import annotations
import json
import sys
from measures13kit import RESULTS, SCRATCH, github_pool, queue_pool, runtime_pool, shape_report
from measures13leg1 import leg1, leg1b
from measures13leg2 import leg2
from measures13leg3 import leg3, leg3_asbuilt, save_results


def main() -> None:
    phases = (sys.argv[2] if len(sys.argv) > 2 else "1,1b,2").split(",")
    print(f"scratch: {SCRATCH} phases: {phases}", flush=True)
    gh = github_pool(30)
    qu = queue_pool(30)
    rt = runtime_pool(30)
    RESULTS["shapes"] = {"github": shape_report(gh), "queue": shape_report(qu),
                         "runtime": shape_report(rt)}
    print(f"shapes: {RESULTS['shapes']}", flush=True)
    pool = gh + qu + rt
    save_results()

    if "1" in phases:
        print("leg 1: stores at plateaus...", flush=True)
        RESULTS["leg1"] = leg1(pool)
        save_results()
    if "1b" in phases:
        print("leg 1b: concurrent ingress...", flush=True)
        RESULTS["leg1b"] = leg1b(pool)
        save_results()
    if "2" in phases:
        print("leg 2: endpoint attacks...", flush=True)
        leg2_out = leg2(pool)
        RESULTS["leg2"] = {"cases": leg2_out["cases"]}
        print("leg 3: as-built probes...", flush=True)
        RESULTS["leg3_asbuilt"] = leg3_asbuilt(leg2_out["base"])
        leg2_out["proc"].terminate()
        leg2_out["proc"].wait(timeout=30)
        save_results()
        print("leg 3: live-read measurement...", flush=True)
        RESULTS["leg3"] = leg3(pool, SCRATCH / "leg1-sqlite" / "journal.db")
        save_results()
    print(json.dumps(RESULTS, indent=2, default=str), flush=True)


if __name__ == "__main__":
    main()
