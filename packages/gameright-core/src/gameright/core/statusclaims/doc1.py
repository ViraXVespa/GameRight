"""The claims ledger: the contributor protocol's §3 claims,
parsed across the watched boards (incorporation step 3,
issue #508).

Claims live as protocol comments on issues, and until this
check the 48-hour lapse rule was enforced by memory: nobody
could read, in one place, who holds what, since when, and
what has lapsed — a second live claim on a held issue was
discovered by collision, if it was discovered at all. The
ledger is a claims read in the roadmap-derivation family:
it parses the §3 grammar across the watched repos into one
record and gates it:

- **no issue under two live claims** — two agents' claims
  live on one open issue is a **collision**, named with
  both claimants, the earliest standing (the protocol's
  *first claim wins*);
- **lapsed claims flagged** — a claim whose window has
  closed is printed on the ledger as lapsed, a flag and not
  a failure: the protocol makes lapsing a normal event, the
  release valve that returns an issue to the pool.

**The grammar** is the protocol's canonical format: a
comment opening with ``/claim`` (its first non-blank line)
and carrying ``Agent:`` and ``Date:`` lines, plus the
ledger line that is actually in force. GameRight's claim
act posts ``Row:`` (``<system> — batch: <name>``, or the
door form ``none — door:<door>``). An Address-form comment
carries ``Address:`` instead — a door, a ``door.job``
address, or an exception word (``programme``, ``none``,
``underdetermined``) — and the ledger reads that line too.
A comment that carries both must name the same claim. The
Active Work cross-check (step 1, ``statusactive``) reads
the grammar loosely — a claim counts there on a valid date
alone, because that check only asks whether a stream has
live work. The ledger is the full-grammar reader: a
comment that opens with ``/claim`` but fails the grammar
— a field missing or empty, a date that is not a real
YYYY-MM-DD date, the two lines disagreeing — is a
**malformed** record of its own class, named with its
defect, never guessed into validity. The door slot on the
claim act accepts a name only when ``design/routes.yaml``
names that door; this reader still parses a Row comment
whose door token the map does not name, so a hold already
on the board stays a hold.

**Liveness** is step 1's definition, extended by the half
step 1 deferred to this step. A claim is live while its
last activity stands within 2 hours of the run instant,
the boundary included: a claim exactly 2 hours old has
had its 2 hours, not more (the standing term is the
Author's 2-hour expiry, restored on issue #1460; the
protocol's written figure was 48 hours until her word
replaced it). Activity is the claim itself,
any later comment on the issue that is not another agent's
claim block (a progress note, in the board's own record —
a rival's claim is a competing act, not a note on the
standing claim), and the PR half step 1 named as this
step's computation: an open PR that references the issue
and was opened at or after the claim's first block counts
as the claim's PR, and its creation and latest update
stand as activity. A holder's release comment is parsed
since issue #681 gave the release its own grammar
(below): a released claim ends at its release, and the
release is where a hold's end becomes visible
mechanically — the lapse flag is what remains for holds
nobody released.

**Supersession, pinned.** Identity lives in the grammar —
the ``Agent:`` line is who is claiming — so supersession
does too. A later claim block by the *same* agent
supersedes that agent's earlier block: the ledger's record
(Row, batch, date) is the latest block's, and the hold's
*since* is the first block's, because the hold began then.
A prose correction note — the house's own practice on
issue #493, where a holder's note corrected a claim's Row
slug — carries no grammar identity, so the ledger counts
it as progress activity and never as an amendment of the
parsed record: the thread is the record the house keeps,
and this reader does not rewrite parsed fields from prose.
A later claim by a *different* agent never displaces the
standing one (§3); while both stand live, the issue is the
collision the gate names.

**The sweep's comments stand outside activity (issue
#837).** The claims sweep (``status claims-sweep``, with
its single-event handler ``status claims-event``) posts
its act records as comments carrying a hidden marker
(``statusactive.SWEEP_MARK``): a lapse's pool-return
note, a collision's naming, its lift. Those comments
are machinery, not progress notes — counted as
activity, a lapse note would revive the very hold it
names as lapsed — so this ledger (and the Active Work
reader it extends) stands them outside the activity
computation entirely: they parse as no claim and no
release, and they move no claim's window.

**The release grammar (issue #681).** A comment opening
with ``/release`` and carrying ``Agent:`` / ``Date:``
lines is the holder's release of its claim on that issue
(no ``Row:`` — the release is of the agent's hold,
whatever its row). A release by the same agent standing
at or after that agent's latest claim block ends the
hold at the release's instant: the claim's state is
``released`` — not standing, not lapsed — and no later
activity revives it. The agent's blocks split into holds
at its releases, and the ledger's per-agent entry reports
the latest hold (its *since* is that hold's first block):
a claim posted after a release is a new hold, not a
revival of the released one. A release by an agent
holding no claim on the issue, or standing before its
claim, is inert — it releases nothing and is no defect.
A comment that opens with ``/release`` but fails the
grammar is a malformed record of the standing class,
named with its defect beside the claim attempts: a
hand-posted release fails the way a hand-posted claim
does. A released claim is flagged like a lapsed one — a
flag, never a failure — as the pool return it is, and an
issue whose claims all stand released reads verdict
``released``. The acting half of the protocol — the
command that posts these blocks and the claim blocks,
keyed from the issue's derivation record — is
``gameright status claim`` (``statusclaim``); this
module remains the reader both acts are judged by.

**The assignment form (issue #1460, re-homed
GR #1729).** A board whose declared claims form is
``assignment`` carries its claims in the issue's
assignment field and the journal's claim derivation
instead of comments. Under GR #1729 the derivation is
the holder record: a claim is effected programmatically
when the journal event that triggers work on the issue
lands — the worker's start — and stands in the
journal's own projection until the worker's finish,
departure or death releases it; there is no separate
claims ledger and no hand act appends one. The
assignment field is corroboration, not a constituent:
it carries THAT the issue is held (it names the acting
account, never the holder), and a derived hold stands
whether or not the field was set.
``issue_ledger_assignment`` is this module's reader of
that carriage — the same verdicts, computed from the
journal leg's standing claims (``statusclaimjournal``)
joined with the board's assignment fields: a hold
stands while its activity stands within the window; a
dead hold under a standing assignment is the lapse
residue and the assignment an **assignment fossil**; an
assignment with no derived hold reads **unrecorded** (a
hand-set assignee the journal never effected). The
journal read is the serve's composed read of the
derivation — whole by construction, no scan and no
window — so the windowed read's **scan-bounded** state
retired with it: no hold stands beyond the read's span,
because the read has no span to stand beyond. An
assignment board whose journal cannot be read stands
unverified, never zero.

The gate judges the standing board. Two claims that
overlapped in the past but no longer stand live together
read as the lapse they ended in, not as a collision: the
gate's question is what holds *now*.

Per claim the state is ``standing`` (the one live claim on
its issue, or the earliest of a collision), ``colliding``
(a live claim on an issue another live claim stands
earlier on), ``released`` (its holder released it), or
``lapsed``. Per issue the verdict is
``held``, ``collision``, ``lapsed``, ``released``, or ``malformed``
(claim attempts stand, none of them a claim). The
section's state is ``collision`` when any issue collides,
``partial`` when nothing collided but a board could not be
read, ``flagged`` when lapses, releases or malformed claims stand
and nothing collided, and ``clean`` otherwise. A board
that could not be read is a named unknown — its repo's
verdict is ``unverified``, never a zero.

"""
