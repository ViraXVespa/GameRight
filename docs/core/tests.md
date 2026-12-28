# gameright prove tests — the split test files' allocation

The numbered test families (`test_<family>_1.py` …
`test_<family>_N.py`, standing in the root `tests/` and each
package's `tests/`) grow by allocation: a landing that splits
a test file at its cap, or births a per-slice suite file,
needs the family's next number. That number is assigned at
the merge, never claimed in-branch — two landings in one
family in the same hours both reading the standing maximum
was the rendezvous (GR #2207's census, entry 21: two builds
created `test_domainconsume_10.py` in one night, and the
merge paid a renumber by hand).

## The working name

A part that would take a family number rides in its PR under
a working name unique by construction:

```
test_<family>_next_<slug>.py
```

The slug is the landing's own (its card, with a distinguisher
where one landing births more than one part in a family).
Every standing check collects, deals, and runs the part under
its working name — the suite machinery reads families, not
numbers — so the PR proves the part exactly as it will stand.

## The acts

- `gameright prove tests next` — advice: the standing working
  files, the number each takes, and the references that follow
  it, computed from the tree as it stands.
- `gameright prove tests land --merged` — the merge act, in
  the changelog landing step's form: run on a clean checkout
  of the merged tree, it assigns every standing working file
  its family's next number — one past the standing maximum, in
  the family's standing padding (one family zero-pads; the
  convention is read from its names) — in landing order, as
  one mechanical commit. A family's holes stand; the act never
  fills one and never renumbers a standing part.

The assignment carries its re-keys in the same commit: the
references naming the old stem in the suite directory
(sibling imports — split parts import each other), the
suite's `shard-weights.json` seed, and
`design/platform_cases.yaml`. Each substitution is counted in
the plan and verified as applied. References standing as
history — `design/prove_rules.yaml`'s diff-drift pairs — are
classified, never re-keyed; any other reference the act
cannot classify is a refusal, named. A working file carrying
a file-cap baseline claim is likewise a refusal: the claim's
own act renames it first.

The branch-side form does not exist: without `--merged` the
command refuses, naming the merge act. A number read off a
base that can move before the merge is the coupling the
working name retires. `--dry-run` plans and verifies, and
writes nothing.
