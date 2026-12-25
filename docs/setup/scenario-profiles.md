## Scenario profiles: a setup carries what its scenario needs

Setup is guided by the project's usage scenario — a
setup carries only what its scenario needs. Two profiles
name the shapes. The starter takes the scenario as a
plan input — `gameright setup starter --scenario
<profile>` — and adjusts the installation to it; the
profile is recorded in `SETUP_NOTES.md` as data (a
machine-kept block between the `gameright-scenario`
markers) which the tools read back: it supplies later
starter runs' defaults, and `setup proof`'s closing set
and `setup ci`'s generated check set follow it.
Omitting `--scenario` takes no profile — the plain
shape.

**Shared multi-agent repo** (`--scenario shared`) —
several people and agents work in the repo at the same
time (the shape of a project whose tracker carries agent
issue triage and claims). It carries the coordination
machinery: the full tier; the `status` family in working
use (packets, claims and decisions verification, gates);
the coordination modules (`sessions`, `worker`,
`automation`), laid down by default; and the full
closing-check set — `setup proof`'s set adds the
coordination verification steps (`status claims-check`,
`status decisions-check`, `status gates-check`) as
never-skipped steps, and, once the tree declares its
coordination config in `design/status.yaml` (the
declaration those checks read), `setup ci` wires the
same three as CI jobs, so simultaneous work is checked
the same way whoever lands it.

**Solo-operator repo** (`--scenario solo`) — one
operator works in the repo (the shape of a single-author
game project). It carries the working core: the
design/protocol system, the checks either tier defines,
and a bug-report route needing no agent machinery. It
omits the coordination layer — no status-packet
discipline, no claims or decisions registers, no
coordination modules — and the starter pre-fills those
omissions as deliberate skips in `SETUP_NOTES.md`, so a
later session reads the absence as the decision it was.
A solo tree's closing set never carries the coordination
steps.

Changing the profile re-opens exactly the affected
steps: the added steps stand owed, the dropped steps
take no part, and the fingerprinted steps' verdicts
stand (the profile is not among their inputs). The
change is a re-run naming the new profile, with
`--force`: the module set changes with it, and a set
change is deliberate — the run names the differing
files, `--force` replaces them, and the old profile's
module docs stand as left standing (named in the run's
output and the protocol index) until the owner deletes
them or the selection renders them again. A scenario
block naming no profile is refused in plain words by
every reader: the record is the tools' data, and nothing
is read past it.
