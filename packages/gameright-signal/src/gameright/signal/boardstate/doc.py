TEXT = """The board-state reconciler (issue #1140): triage labels and
links maintained by a mechanism, not by attention.

Triage state on a board decays by two deterministic paths.
**Discharge decay:** an issue closes, and nothing re-reads its
dependents — `blocked` labels outlive their bars (#1052's label
outlived #1051's closure; #1091's the same day). **Intake
decay:** a filing leaves its desk's hand without its state
whenever the filing act is the only act (#1123/#1124/#1128/
#1135 filed with no labels and no staging on their faces).
The cost is not tidiness: the pool-staffing signal (staffing.py)
reads the board's staging terms to name buildable heads, so a
stale `blocked` hides buildable work from the house's own
staffing mechanism. This module is the mechanism half of the
cure: a pure function of a board read that computes the
reconcile set and the flag set. An agent is woken only on the
flagged residue.

The board read, per open issue: its labels, its face (body and
comments), its created-at, and its native blocked-by links with
each blocker's state, read through GitHub's issue-dependencies
API. Native links on this board are same-repo; a blocker is
stated by its number in the issue's own repo. The read is
the staffing signal's board in the same terms — the wait labels
are ``conventions.WAIT_LABELS``, and a wait is carried the way
the lost-waits census (census.py) states it — so this
reconciler's notion of buildable and the staffing signal's
agree by construction.

**What counts as a bar named on the face.** A face names a bar
when its text — waits declared about *other* issues blanked
first — carries a wait declaration in the board's own forms.
The blanking is the elsewhere discipline the census
states, in this module's narrower form: only a wait
declared with another issue as its subject ("#501 is blocked
by #499") is blanked. The canonical object form — "blocked by
#N" — is the issue's own bar and is never blanked.

- an **issue bar**: ``blocked by #N`` or ``gated by #N``;
- a **non-issue bar**: ``blocked by`` / ``gated by`` not
  followed by a reference, ``blocked on``, ``waiting on/for``,
  ``waits on``, ``held for``, ``halted under``, ``stands
  halted``, ``awaiting (a) verdict``, ``needs a design
  decision``, ``the operative bar``, or a ``Bar:`` field line.

A bare ``#N`` reference in prose is not a named bar (#1052's
face references many issues and names no wait). Prose staging
("staged behind the release step") is not a wait declaration
(#1135 at filing named no bar, and the audit read it the same
way).

**The certain case** — the reconcile set. Every condition is
required; anything short of certainty falls to a flag, never
to an autocorrect. An open issue labelled `blocked`, with
`blocked` its only wait label, whose native blockers were
read, number at least one, and are all closed, and whose face
names no bar beyond those blockers themselves: its bar has
discharged and nothing else stands. The act removes the
`blocked` label and records itself on the face.

**The flag set** — judgment cases, stated by form:

- ``blocked-unnamed``: `blocked`, links read and empty, no bar
  named on the face (the #1135-at-filing form).
- ``spent-link``: blockers all closed, but the face names
  another bar — another issue, a non-issue bar, or another
  wait label standing — so the link is spent and the stated
  bar has moved on (the #941 form).
- ``untriaged-filing``: an open filing older than the grace
  window carrying no triage state — no label of any kind and
  no native link.

**The grouping axis** (issue #1181): the same decay on the
grouping half of triage state. The Author's standing rule
(2026-12-18): every body of work stands grouped — under a
milestone, its issues carrying the board's task-related
grouping — set at filing, not cured later; a family standing
bare is a triage defect of the same class as a stale blocked
label. The board read therefore also carries, per open
issue, its milestone (the title, or none standing) and its
parent (the sub-issues read, in the blocked-by read's form:
``None`` when the reading failed, an empty reading when read
and no parent stands).

**The narrowing (issue #1230).** As first built, the axis
grouped the boards by a substitute's vocabulary: labels in
the ``task:`` family (the signaling family's task groups)
and the ``row:`` family counted as an issue's grouping, and
as whole evidence that a family stood. Those names share
nothing with the map each board's repo carries —
``design/routes.yaml`` and its code-map, whose doors are
the addresses the rest of the system resolves work by.
The axis is re-pointed at that map, and narrowed to what
is truly board state. Per standing form:

- the reconcile set and the label/link flags
  (``blocked-unnamed``, ``spent-link``,
  ``untriaged-filing``) **survive unchanged** — spent
  links and unnamed blocks are board state, not
  vocabulary;
- ``grouping-no-milestone`` **survives, its evidence
  changed**: family standing is parentage alone — an open
  issue **stands in a family** when it is a sub-issue of
  an open umbrella (its parent stands open in the read)
  or is an umbrella (another open issue in the read names
  it as parent). A grouping label is no longer evidence
  of anything;
- ``grouping-no-task`` **retires**: its judgment and its
  evidence were the substitute's vocabulary entire. Its
  standing episodes in a caller's latch record simply
  never stand again, and clear as episodes do;
- the grouping rule's second half is judged in the map's
  terms by two new forms, below.

"""
