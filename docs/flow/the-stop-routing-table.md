## The stop-routing table

The corrective edit above was built by hand, inside the
runner, because the flow declaration had no stop half.
The routing table is that half, as data: a top-level
`stops:` mapping beside `steps:` in `design/flow.yaml`,
one entry per step, one row per outcome, each row a
disposition. Atlas ADE's conductor routes its stops
through a table like this and is thanked in the
[credits](../credits.md); GameRight's rows name steps and
outcomes from the declaration's own vocabulary rather
than command strings.

**The outcome vocabulary is the run record's.** Every
step can return `failed` — the step could not complete,
and its product does not stand. The prove step (the step
named `prove` carrying a prove implementation, the one
the prove binding runs) can additionally return a
verdict: `fail` (the step stands done and its verdict is
FAIL — a harness state is not a verdict, and the table
keeps the words distinct) and `unproved` (done, and
nothing was judged). The other record states are not
stops: done proceeds, a prove PASS proceeds, `skipped`
is a recorded absence the plan already accounts for, and
`awaiting` is the assignment state mid-contract,
completed by the same command's deposit.

**The dispositions are three:**

- **retry** — run the step once more. A bare word is the
  whole row; retry carries no payload, because its bound
  is its meaning.
- **re-enter** — re-enter a named step (`step:`),
  declared earlier than the row's own step: re-entry
  enters a step that has already run. The corrective
  edit is this table's canonical row — `prove/fail`
  routes to `re-enter implement` — and the runner's
  one-re-entry bound is the row's act.
- **park** — stop the run and put the stop to a person.
  A park row carries all four parts: a `question`, a
  `recommendation`, a `default` (what stands if no answer
  comes) and a `deadline` (when the answer is owed by). A
  park missing a part is refused — it is a hang with
  better manners.

**One row is built in and no declaration writes it: the
same stop twice parks.** A stop that returns after its
row's disposition is spent — the retry used, the
re-entry answered and the verdict still FAIL — parks,
with the stop itself as the question. A model never
loops on its own mistake; that rule is wound-evidence
from the prior art's collapse, and it is heeded whole.

**Coverage is the check's, and it is total over a
declared table.** When a declaration carries a table,
`flow check` proves every outcome every enabled step can
return carries a row — an unrouted stop is a defect of
the declaration, named by the check, not a hang a run
discovers. Drift refuses the same way: a row for a step
the declaration does not declare, or for an outcome the
step cannot return. A disabled step owes no rows (it
returns its recorded absence, not a stop); rows written
for one stand ready for its return. The check renders
the standing table on its face, rows in declaration
order; a declaration with no table stands as it always
has, and the read names the absence — the stops route by
no table until one is declared.
