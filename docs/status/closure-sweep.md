## The closure sweep: `gameright status closure-sweep`

A close is a two-key act (the waste audit's R3):
the landing evidence is one key, and this sweep is
the second — the outstanding-items enumeration a
close must turn before it counts as a close rather
than a waiver. The failure record is long and
specific: a corrections programme closed with ten
store instances carved out as "documented
limitations", was re-opened on the Author's order,
then closed again with a 28-subject ingest
outstanding — caught by her again; issues reported
"queue drained" while buildable defects stood open;
builds that landed while their issues never
auto-closed, lingering as false open work until
closed by hand with evidence. Closes were
hand-verified, and the hand kept missing what the
record already carried. This sweep (issue #638) is
the enumeration, produced from the same run's data.

`gameright status closure-sweep --repo owner/name
--issue N` reads, in one run, the named issue's
record (its title, body, comments, labels and
state, through `gh issue view`), the items that
cross-reference it (from its timeline — only the
numbers are taken; no state is trusted from an
event's embedded copy), and the live state of
every linked number (one `gh api` read each). The
board is named with `--repo`, always: a sweep's
target is never guessed from the configured pool.
The sweep enumerates:

- **open linked issues and PRs** — every `#NNN`
  the issue's body or comments name, and every
  item that cross-references it, standing open (a
  PR open and unmerged). A merged PR is landing
  evidence and counts as landed, not outstanding;
  a closed issue or a closed-unmerged PR is a
  disposition that stands, counted settled. The
  sweep reads at most fifty linked states in one
  run; a record linking more names the rest as a
  gap rather than passing over them.
- **declared un-ingested sets and un-presented
  cases** — lines in the issue's own record that
  declare them, in the record's state-asserting
  forms (not ingested, not yet ingested, ingest
  outstanding, awaiting or pending ingest; not
  presented, not yet presented, never presented,
  presentation outstanding). Each item quotes its
  declaring line and names where it stands — the
  body, or a comment with its author and date —
  so the closer judges the declaration itself,
  never the sweep's paraphrase of it.
- **carved-out limitations** — a line declaring a
  limitation as the disposition of work, in a
  declaration form: a documented or known
  limitation, a `limitation:` label, a carve-out
  standing as a limitation. A line that negates
  one ("no limitations stand", "limitations:
  none") declares nothing and is not an item;
  that negation guard is the grammar's named
  limit, and every other declaring line is the
  closer's to judge from its quote.

  The grammar names declarations, not mentions:
  a line that merely lists the sweep's own
  categories (an issue specifying this very tool
  is the type case) declares nothing, and a bare
  adjective ("un-ingested sets" in a list) is a
  mention until a form asserts its state. That
  tightness is deliberate — a gate that names a
  waiver over mentions teaches its closers to
  ignore it.

The verdict gates the close the way gates-check
gates the registry. The state is `clean` when
nothing stands outstanding and every source was
read — the close's second key turns, and a close
from there is a clean close. It is `outstanding`
when any item stands: closing over the named
items is a **waiver**, and the run says so on its
face — the close would record the waiver, not a
clean close. It is `unverified` when a source the
sweep needs could not be read (the issue itself,
its cross-references, or a linked item's state,
each standing as a named gap) and nothing else
stands outstanding: a close must not stand on a
sweep the run did not finish. An issue that
already stands closed is named as such, and its
sweep reads as a post-close audit. The run reads
only — it writes nothing and closes nothing; the
gate is consulted at close time, like the
registry's — and fails on any state but clean.
