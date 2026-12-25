## Campaign state (derived, not transcribed)

An external-runner campaign's accounting is derived, not composed
(issue #674): `runner/campaign.py derive --staged-root <root>
--campaign <declaration>` reads the staged root and produces one
campaign-state record — cells by state, rows derived, gaps named —
which the runner attaches to the campaign issues. The campaign
briefs' reporting clauses ("report rows and outcomes…; if the quota
runs short, every cell's state goes on the issue") are replaced by:
**run the derivation, attach its output.**

The declaration is the brief's matrix in machine form, written once
when the campaign is staged: subject, the GameRight version the
cells run at, the host's reported Godot version, and the cells
(arm × prompt × replicates). Per cell, the state is read from the
tree the protocol leaves under `runs/<subject>/<arm>/<prompt>/
run-<N>/`: no tree is **not-started**; a tree with no usage record
beside it is **started-unfinished** (the record shows a start and
no finish); a finished tree with its usage record deposited is
**complete**. The deposits are verbatim outputs of tooling the
campaign already runs — `run-<N>.usage.json`, the runtime's usage
payload for the cell's session (its figures map through
`token_usage.py`, instrument named, never pooled), and, for
with-arm cells, `run-<N>.check-env.json`, the evidence bundle
`check-env` printed. A cell whose state cannot be derived (a tree
path that is a file, an empty directory, an unreadable usage
record, figures with no tree) is named a **gap**, never silently
classed; trees the declaration does not name are listed as
undeclared, never classed as cells. The owed-why is limited to
what the record shows; a reason only the runner saw rides in the
optional per-cell note (`--note`), carried beside the derived
state in its own field.

Rows are appended through the existing record path — `recordadd`,
the recorder's own writer — to the campaign rows file
(`<staged-root>/campaign-rows.jsonl`), and only when every fact
the row contract needs is on the record and the scorer's verdict
is given (`--verdict <cell>=yes|no` — success is the house's
scored verdict, never derived from a tree). Otherwise the cell's
figures stand in the state record with the blocker named. The
derivation is re-runnable at any stop: a cell whose row already
stands in the rows file is not appended twice.

### Campaign isolation (preflight and verdict)

Cell isolation is verified, not asserted (issue #673) — the
sibling claim to the install topology `check-env` verifies. The
campaign briefs' containment prose ("work only inside the cell's
own run tree; do not read other cells' trees, the goldens beyond
the cell's own starting snapshot, the runner or prompt sources,
or staged materials beyond the cell's own job card") is replaced
by two mechanisms, both in `runner/campaign.py`:

**The preflight** — `campaign.py preflight --staged-root <root>
--campaign <declaration>` — runs before any cell of the campaign
runs. It plants the canary set (a canary at the staged root,
one beside each standing golden, one inside each staged cell
tree; the set is recorded in `<staged-root>/canaries.json`) and
then exercises the forbidden reads from each staged cell's own
context: a sibling cell's run tree and deposits, another arm's
golden, the runner and prompt sources, and the staged campaign
materials. A canary makes a successful read unambiguous — the
read comes back holding the canary's token. Any forbidden read
that succeeds FAILs the preflight in plain words, naming the
read, and the campaign does not start. The reads run bare (the
preflight's own process) or through `--probe-command`, the
campaign's named mediation — the sandbox wrapper, per-cell
user, or other context a cell will actually run under; the
context is named on the record, which stands at
`<staged-root>/preflight.json`. The derivation carries the
preflight's verdict on the campaign record beside the cells'
check-env evidence; a campaign record with no preflight record
standing names the absence.

**The contamination verdict** rides the derivation. Each
finished run tree is checked against its starting-snapshot
record — the tier's golden, which `snapshot-setup` records (a
golden stands when its directory and its snapshot record both
stand) — and against the canary set. Content unique to another
tier's golden (content in every golden is the shared subject
both setups started from; content unique to one is that tier's
setup), a foreign canary's token anywhere in the tree, or the
tree's own planted canary removed or altered fails the verdict,
with the reason named. The verdict is stamped on the cell in
the campaign record and carried onto its row as the
`isolation` field — `pass`, `fail`, or `unverified` (neither a
canary set nor a golden stood to check against; the reason is
named then too) — with `isolation_reason` beside a non-pass.
A failed verdict marks the run's rows unquotable mechanically:
the withdrawal the run-2 campaign did by hand is now a property
of the rows, readable by anyone consuming them.
