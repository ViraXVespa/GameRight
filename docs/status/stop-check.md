## The stop check: `gameright status stop-check`

The checks above face the watched repos and the house's
reporting channel; this one faces the house's own
stand-downs. A stand-down is an act whose claims are
checked in the act: when the house stands a system
down — gates off, a lane parked, a deployment stood
down — the act makes claims about the stood-down
state, and this check verifies them against the live
configuration and its surfaces, in the same act, and
reports what does not stand down as it claims. The
specimens are the claims nobody checked: a gate stood
down in its read and untouched in its render, a
scoping list that omitted what its own header names,
a worker row standing open past its seat's end, a
stood-down derivation still invoked on its route.

The act names its claims in a **stand-down record**:
a JSON file declaring each stand-down — its
`subject`, its `act` (the standing-down act's
citation: a date and a source — a URL, an issue or PR
reference, or a commit; an uncited act is the named
defect **uncited-act**), an optional `tree` (the repo
tree its claims stand in, relative to the record's
home), and its `claims`. The path resolves in order:
`--record PATH`, then the `stand_downs:` path a
profile (or the top level) declares in
`design/status.yaml`, then `stand-downs.json` at the
watching tree's root. With `--record` the config is
not loaded at all: the record is the run's only
input. `--tree` overrides every entry's tree for the
run — the form a specimen run over one tree takes.

Each claim names one of five classes, with its
subject in the class's own terms:

- **gates** — `{"class": "gates", "check": "docs-size"}`:
  the check's gate declaration reads stood down
  (its composed prove-rules entry carries
  `gate: off`), and its render agrees — the
  generated workflow standing in the tree carries
  the check in its stood-down form. A declaration
  not off is **read-not-stood-down**; a declaration
  off whose render still enforces is
  **render-not-stood-down**. The render leg reads
  the generated surfaces standing in the tree; a
  render that exists only at merge time is the
  landing derivation's to check there.
- **classify** — `{"class": "classify", "list": "no_tests", "kinds": {"words": [...], "generated surfaces": [...]}}`:
  the claim states the kinds the list's own header
  names (read from the workflow header's description
  of the class) and the patterns each kind must
  cover; the tree's declared list is read against
  them. A kind the header names that the claim does
  not carry is **claim-narrows-header**; a kind the
  claim names that the header does not is
  **claim-names-unnamed-kind**; a named kind whose
  patterns the list omits is
  **list-omits-named-kind**. A tree whose list
  stands only in the derivation's defaults declares
  no list this read can compose: the claim is
  unverified on that ground.
- **rows** — `{"class": "rows"}`: the domain serve's
  composed state read (the read the signaling page
  fetches — fetched from `--serve`, or the status
  config's `claims_domain:` url, or handed with
  `--rows-read PATH` as taken in the act): a worker
  row standing open and carrying work whose seat's
  finish stands recorded in the same composition is
  **row-past-end**. No serve read stands reachable:
  unverified, never a pass.
- **queues** — `{"class": "queues", "desk": "GameRight", "ids": [15, 16]}`,
  or the whole-lane form `{"class": "queues", "desk": "GameRight", "whole": true, "held": [15, 16]}`:
  the desk queue's rows, handed with
  `--queue-read PATH` as the layer's own list act
  states them. A parked item standing in a live
  state (standing or taken) is
  **live-work-in-stood-down-lane**; under the whole
  form, a held row the claim does not declare is
  **undeclared-staging** — held rows the claim
  declares are the park's own stated form, checked,
  not faulted. No handed read: unverified.
- **route** — `{"class": "route", "derivation": "...", "invocations": ["..."]}`:
  the tree's invoking surfaces (the workflows, the
  generated catalogue, the routes declarations) and
  any surfaces handed with `--surface PATH` are
  searched for the claim's stated invocation
  strings; a standing invocation is
  **route-still-runs**, naming the surface and its
  line. A route claim naming no invocation strings
  is malformed.

The verdict is per claim — **stands**,
**does-not-stand** (the defect named, in the family
the defect stands in, so the act's filing is
mechanical), or **unverified** (the live read could
not be taken, its ground named) — and the run fails
on any state but sound: a stand-down is not complete
until its claims check clean, and an untaken read is
not clean. A record that cannot be read, or carries
no stand-downs, is unverified whole — never an empty
pass.

```bash
gameright status stop-check --root ~/workspace/coordination
gameright status stop-check --record ~/workspace/coordination/stand-downs.json --tree ~/workspace/GameRight
```

This one is standalone only, deliberately, like
gates-check: the record is consulted at the
stand-down act — a gates flip, a park, a deployment
stand-down — an event, not a cadence, and a section
in the generated packet would be a stale copy of a
read whose whole point is to be taken fresh in the
act. The check stands nothing down, re-enables
nothing, and edits nothing; it files nothing itself
— the act's hand files what does not check clean, in
the act, in the family the report names.
