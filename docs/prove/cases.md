## The prove cases: `design/prove_cases.yaml`

The ruleset tunes the built-in checks; the *cases* are the
tree's own (issue #545 — the prove programme). A tree declares
its cases in `design/prove_cases.yaml`, a sibling of the
ruleset written in the same routes-subset YAML and held to
the same refusal discipline: a declaration the format cannot
carry is refused in plain words before anything is read from
it, never partially applied and never silently replaced by a
default. A case's name is one word — letters, digits, hyphens
(`guard-action-lands`, `boot-clean`): a kind rides inside the
word (`shot-pause`), never across a colon, because the
declaration grammar reads a colon as the split between a key
and its value. Each case names:

- `covers: [areas]` — the `design/code-map.md` systems-table
  areas the case stands for. An area the code map does not
  declare is a refusal, not a finding: the declaration and
  the map disagree about the tree's own vocabulary. The
  areas are also a route (the reached set, below): a change
  set carrying a path inside an area selects every case
  covering that area, beside the cases' own routes.
- `when: [patterns]` — the case's route: fnmatch patterns
  over the tree's paths, `*` spanning folders. `when: ["*"]`
  is the always class: it fires on every change set, the
  empty one included. A case with no route at all is not a
  refusal — it is a coverage finding (below).
- `when_status: [D, R]` — git-status triggers for changes no
  path pattern can name: `D` a deletion, `R` a rename.
- `run:` — what runs: either the name of a registered prove
  check (`catalogs`, `contracts`, …) or the project's own
  command line. A bare word naming neither is refused.
- `judge:` — how the run is judged, from a closed vocabulary:
  `exit` (the exit code alone), `result` (the command's own
  RESULT verdict), `expect` (lines the output must or must
  not carry, via `expect_present:` / `expect_absent:`), and
  `shot` (a shot flow, named by `flow:`; the flow runs
  through the shot machinery and its marks, its frames and
  the states it stands for are the evidence).
- `why:` — the claim the case proves, in the tree's own
  words.
- `classes: [...]` — the failure classes (above) a failure
  of this case carries.
- `enabled: false`, or `skip:` with its reason — the never
  classes. A skip without a reason is refused: an unexplained
  skip is exactly the hole coverage exists to name.

Declaration order is run order.

## What a case can prove

A case proves what its ground lets it claim. Where
the operation a case stands for has its production
occasion live, the case runs live: a controlled
corpus standing in for the live occasion proves the
corpus, not the operation. A case shaped around a
controlled corpus for a live operation states in its
`why:` what the live run cannot prove — the burden
rides on the claim the case makes, stated on its
face, not carried in a brief-writer's memory.
Specimen harnesses for destructive suites are the
distinct case: scaffolding that lets a destructive
run stand at all, declared as scaffolding — never a
proof substitute, and never read as one.

Not every case is declared. A tree's shot flows are a
registry it already maintains, so each flow on disk
(`tools/data/shot-flows/*.json`, the states file aside)
derives a case of its own: `shot-<flow>`, judged by shot
over that flow, routed on the flow's own definition file
(issue #545, slice S4). A derived case covers no code-map
area — which area a flow belongs to is what derivation
cannot know — so it earns no area credit until a
declaration says so; its states count toward the
shot-states zero like any shot case's. The declaration
composes with derivation by identity: declaring a case
named `shot-<flow>` replaces the derived one wholesale —
its covers, its route, its classes — and declaring it
with `skip:` and a reason is how a tree stands a derived
case down. A declared case naming the same flow under a
different name is the tree's own addition, not an
override: both stand, and the routing table marks the
derived one DERIVED so the doubling is on the face.
Derivation reads the flow files' existence, never their
contents — a flow that cannot run derives a case whose
run answers UNRUNNABLE with the reason.

Two reads ship with the declaration; neither runs anything:

- `gameright prove cases` — the routing table as a view:
  every case in the universe — declared, and derived as
  above — with its areas, its route, its judge and what
  runs, skips and disables named as such.
- `gameright prove coverage` — the universe counted
  against the tree and its verdict ledger (below): per
  code-map area the live, skipped and disabled cases
  standing for it; the uncovered areas; the unrouted cases
  (no route that can fire in this tree); the unproved cases;
  the judge kinds in use; and the shot states. Full
  coverage is four zeros — uncovered areas, unrouted cases,
  unproved cases, unreached shot states without a reason —
  and this read counts all four. The shot states are the
  ones the tree declares in its shot-state sources
  (`tools/data/shot-flows/states.json`): a state counts
  reached when a proved shot case's flow stands for it,
  skipped when a reason is recorded for it (the states
  file's `ignore` entry, or the skip of a case whose flow
  stands for it), and unreached otherwise, named with the
  file that declares it. A tree with no declaration, or no
  readable code map, gets an unverified INFO — never a
  vacuous full-coverage claim.
