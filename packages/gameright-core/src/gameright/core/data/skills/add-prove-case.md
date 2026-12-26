# Adding a Prove case
Skill: add-prove-case
Version: 3
Applies when: a project with prove cases needs one more — a new area, a new behaviour, or a flow with no case standing for it
Summary: Add one case to `design/prove_cases.yaml` that covers a real area, routes on real paths, judges real evidence, and stands proved in the ledger before it is called added.
Routes: local, cloud

Address: this work stands at `prove.cases` — resolve it with `gameright look route --job prove.cases` and read the manual it names only on FAIL or for a flag; the areas a case may cover stand at `doc.code-map`.

1. Read the standing universe first: `gameright prove cases` (every declared and derived case) and the areas in `design/code-map.md`'s systems table. A case named `shot-<flow>` replaces the derived case of that identity wholesale; any other identity is an addition — a flow declared under a different name stands beside its derived case, not instead of it.
2. Write the entry in `design/prove_cases.yaml` — a `cases:` mapping of case id to its settings — placed with its kin (declaration order is run order). `covers:` names only areas the map declares: an undeclared area is a refusal, and the fix is the map or the spelling — never a new vocabulary invented in the cases file.
3. Route it on paths that exist: `when:` fnmatch patterns over the tree's real files (`*` spans folders; `["*"]` is the always class, for whole-tree guards only). Add `when_status: [D]` or `[R]` when the case guards against a deletion or a rename, which no path pattern can name. A case whose route can never fire is a coverage finding, not a case.
4. Say what runs and how it is judged: `run:` is a registered prove check name or the project's own command line; `judge:` is `exit`, `result`, `expect` (with `expect_present:` / `expect_absent:` lines) or `shot` (with `flow:` naming a flow under `tools/data/shot-flows/`). Prefer the judge that reads evidence over the one that reads only an exit code. Add `why:` — the claim this case proves, in one line — and `classes:` only from drift, claim, stale.
5. A case is kept from running by its settings, not by a class: `enabled: false` leaves the case disabled, or `skip:` with its reason leaves it skipped — a skip without a reason is refused, and a skipped or disabled case earns no coverage credit. Skip is for a case that cannot run yet, never for one that fails.
6. Run it alone: `gameright prove prove --case <id>`. It must answer PASS and land in the ledger. A FAIL is fixed — in the tree, or in a declaration that misstates the tree; an UNRUNNABLE is chased to its cause. Neither is closed by editing the case until it stops reporting.
7. Re-read `gameright prove coverage`: the case counts — its area's live count rose, the case itself is absent from the unproved list, and any zero it was meant to close has closed. Report the case's id, its verdict, and the coverage lines it moved.
