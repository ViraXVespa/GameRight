## Running the cases: the runner and the verdict ledger

The umbrella runs the cases beside the built-in checks
(issue #545, slice S2). Over the same change set it selects
the built-ins from, a case is selected by its own route — a
`when` pattern matching a changed path, or a `when_status`
trigger the change set carries — by the always class (a
route carrying the bare `*`), or by the reached set (issue
#747): the tree's code map says which area each path in the
tree belongs to, so the change set's paths name their
areas, and every case covering a reached area is selected
beside the routed ones. The map's coverage is its own —
a listed file, or a folder tick claiming every path under
it — read exactly, never by spelling tolerance, and by
path rather than by existence: a deleted file's path still
names its area, and the cases standing for the area a
change removed code from are exactly the ones the change
must answer to. A tree with no readable code map reaches
nothing; the map's own check names that defect on its own
surface. The selected cases run
after the checks, in declaration order, with `exclusive`
cases serialized last. One named case also runs alone,
whatever the change set selects:

```bash
gameright prove prove --case <id>
```

That single-case form is the Verify discipline's tool: the
cheapest check that would fail, one corrective edit, one
rerun — not a whole umbrella pass.

A case's `run` executes as declared: a project command line
runs without a shell in the tree root, stdin closed; a
registered check name invokes that check with the
umbrella's own arguments. The case's judge kind reads the
evidence — `exit` (the exit code, or a check's status),
`result` (the run's own RESULT line, or a check's status),
`expect` (the named lines present or absent in the output).
A run that cannot start — a command that does not exist, a
timeout, a check that answers without judging — is
UNRUNNABLE, its own verdict class: never a pass, never a
silent skip. A skipped or disabled case whose route fires
is recorded as skipped with its reason and does not run.
A shot-judged case runs its named flow through the shot
toolset's case-runner adapter (issue #545, slice S3): the
verdict is the flow run's own — clean, failed on its error
lines or its frames, or UNRUNNABLE when the flow cannot
run (not found, unreadable, misshapen, or no Godot to run
it). A flow whose declared covers names a state the tree's
shot states do not declare fails on its face, before any
launch. Nothing about the shot protocol or the flow format
changes: the adapter is a caller of the shot machinery,
not a second flow system.

Two more pieces of the run discipline stand over the
outcomes (issue #747, the borrowable core of Atlas ADE's
test stage). A failed case is rerun once, identically —
the same case, the same fingerprint, the same tree — and
a pass on the rerun is the recorded outcome, marked
**flaky** on its row and on the run's face: the case did
not pass clean, and the record says so rather than
dressing the rerun as a first-try pass. A failure that
stands the rerun is probed against the change set's base
— the merge-base of an `A...B` range, `A` of an `A..B`
range, `HEAD` for the working tree — in a scratch
worktree checkout the umbrella makes for the probe and
removes after it: a failure there too is red on main,
marked on its row and **carried** by the run — counted
apart (`cases_carried`), never in the run's failure tally
and never in its failure classes — because the change did
not make it and is not taxed with it. The row's verdict
stands FAIL: the case is red, and the record does not
pretend otherwise. A probe that cannot be taken — no
resolvable base, a case that cannot be fingerprinted or
started there — carries nothing: the failure stands
taxed, exactly as it did before the discipline.

Every outcome is appended to the tree's verdict ledger,
`design/prove-ledger.jsonl` — one JSON row per outcome
naming the case, the verdict, the judge kind, the judging
install (the same stamp the judging-installs gate puts on
every prove verdict; the runner refuses before anything
runs when no judge can be named), the instant, and the
judge's evidence line. A row also names the case's origin
— declared, or derived — and, on a failure, the failure
classes the verdict carried: the classes ride on the
verdict itself (issue #545, slice S4), so coverage's
standing-fail reason names them from the record and the
umbrella's `failed_classes` aggregate joins them beside
the ruleset checks' own. Since the run discipline landed
a row also carries its mark, where the discipline made
one — flaky or red-on-main; rows written before it carry
no mark and read as unmarked. Each row also carries the case's
**fingerprint**: a hash over its declaration, the bytes of
its inputs (the files its `when` patterns match — or the
whole tree, for a case with no path patterns), and its
judge kind and parameters. A shot case's inputs always
include its flow's definition file, whatever its route
matches: the flow's bytes determine the states it stands
for, so a flow edit stales its verdict. That fingerprint is what makes
coverage's third zero a measurement instead of a claim:
`prove coverage` recomputes each live case's fingerprint
and counts the case unproved unless a PASS verdict stands
in the ledger over the fingerprint it has now — a case
that never ran, whose inputs moved since its last verdict
(stale, and named stale), or whose standing verdict is a
failure is unproved, with the reason printed. The ledger
is append-only and machine-written; a line the reader
cannot use refuses the coverage read in plain words rather
than judging cases against a partial record.
