"""The Author's ingress route (GR #1730): her input,
processed in the livestream work's own route, landing as
rows in ``sanitized_texts``.

The design of record (GR #1721) carries a separate route
for the Author's ingress inside the livestream work: her
input processed into safe and condensed output, displayed
only while the livestream is running. Her Question 7
correction states the route and its history: "There was
supposed to be a separate route for my ingress as part of
the livestream thing, and part of that was processing my
input into safe and condensed output to be displayed only
when the livestream is running. The 🤦 thing was supposed
to be as simple as adding a char check in the output
processing and wiring an 'if true' to an event trigger
that gets wired to the signal page." The house built a
separate watcher instead (the facepalm poller, retired
GR #1566); this module is the route as designed, in the
settled SQL design's form (GR #1760). It is not a page
control: the route displays her processed input, and the
standing ruling — livestream control forbidden on the
signal page in every form — is untouched; nothing here
sets the livestream's state: the mode stands on the
periods record (GR #3212), and the read below only takes
the open period's start as it is derived.

**The processing** is three acts, in order:

- **The safety screen, in and out.** A closed set of
  credential-shaped pattern classes (below), matched
  mechanically — no model, no judgement — on the raw
  input as it enters and again on the gist before it
  is stored, so a credential-shaped string never
  reaches the stored text by either path. A match
  is replaced by a marker naming its class
  (``[screened: credential-assignment]``); the screen
  reports the classes it hit, by name only — a matched
  value is never carried anywhere, not even into the
  processing's own record.
- **The ambiguous-case check, on the input.** A
  general check over the input as it arrives — the
  screened input, before the gist touches it — for
  the closed named flags of
  ``domainschema.FIGURE_FLAGS``: each flag's marker
  character standing in the input lands the flag on
  the row. The check stands on the input by the
  Author's ruling (GR #2422): under the earlier form
  it read the processed output, and a gist that
  dropped the marker — the experiment's model
  specimens did exactly that to the 🤦 — silently
  un-landed the flag; on the input, nothing a
  condensation does can un-land it. The 🤦 is the
  set's first member (``facepalm``), not the check's
  purpose: the check is the table
  :data:`AMBIGUOUS_CASES`, one row per flag, and a
  flag with no row in the table is never landed.
  Detection stands here, at processing; the flourish
  effects stand at display, the page's act, wired from
  the row's flags and the read layer's figures accounting
  (``domainread``'s ``standing_figures``, a count over
  the rows carrying a value).
- **The gist.** The condensation in the design's
  form: one constrained call per message, one line
  out, length-capped at the gist's word cap
  (:data:`GIST_WORD_CAP`) — the line the route
  stores and the page displays. The Author waived
  fidelity for this output — "it's fine if this is
  an abstraction. It may be funnier that way. It
  just needs to tell viewers what is happening(ish)."
  Two condensers stand in :mod:`.gist`: the
  extractive clause condenser (TextRank over the
  message's clauses under the cap — the experiment's
  strongest standing candidate, deterministic, every
  word of its line standing in the input) is the
  route's standing form; the model condenser (a
  small local model under the fixed prompt) stands
  built and is engaged only where a caller names a
  model — the model choice is the Author's, her
  eyeball the bar, and no silent fallback stands
  between the two.

**The write** is the domain layer's own discipline (GR
#1765): one signal, one transaction, the row inserted
into ``sanitized_texts`` — the separate table the Author
directed, carrying the ref of the ledger entry the text
was generated upon in ``source_ref`` — and the notice
fired inside the transaction, through the recording
function (GR #3027), on the domain channel with
a key payload, delivered at commit. A redelivery of the
same ledger entry writes nothing and fires nothing: the
standing row is the record, and reprocessing is not a
route act. The read layer's presentation trigger stands
on ``sanitized_texts`` beside this write, so a landed
row also wakes the prepared state's refresh — the
received-message notice the page's viewers stand under.

**The display read** (:func:`display_texts`) is the
page's read of this route's output: rows from
``sanitized_texts`` only, never the source rows the text
was generated from, and only the rows standing at or
after the open livestream period's start — the caller
derives the period from the record (GR #3212) and
states its start; no period standing open means the
rows are not returned at all — off means absent. This
module sets nothing.
"""
from __future__ import annotations
from ..domainwrite import DOMAIN_CHANNEL, domain_payload
from .author import (
    AuthorIngress,  # noqa: F401
    IngressReceipt,  # noqa: F401
    display_texts,  # noqa: F401
    replay_texts,  # noqa: F401
)
from .gist import (
    GIST_PROMPT,  # noqa: F401
    GIST_TOKEN_CAP,  # noqa: F401
    GIST_WORD_CAP,  # noqa: F401
    ModelGist,  # noqa: F401
    clause_gist,  # noqa: F401
    gist_line,  # noqa: F401
)
from .screening import (
    AMBIGUOUS_CASES,  # noqa: F401
    ProcessedText,  # noqa: F401
    SCREEN_CLASSES,  # noqa: F401
    SCREEN_MARKER,  # noqa: F401
    ambiguous_flags,  # noqa: F401
    process_text,  # noqa: F401
    screen,  # noqa: F401
)
