## Prove

Every job ends proved, under this tree's own ruleset
(`design/prove_rules.yaml` — the checks, their triggers
and their failure classes are the tree's data, not the
tool's habits):

- `gameright prove prove` over the change, read in full. A
  failure carries its class — drift (a derived surface no
  longer matches its source), claim (a doc's claim
  disagrees with its own record), stale (a surface names a
  superseded or retired thing) — and the class says what
  kind of fix the failure wants.
- No new UNMAPPED: a file a sweep adds or moves is on the
  code map in the same change.
- Warning-touching work runs against a saved baseline, not
  a one-shot verdict: save the baseline before, diff after.
  NEW fails the job; FIXED is reported as fixed.
- Gates are batched by kind and run once, with at most two
  reruns. A gate whose output was not read did not run.
