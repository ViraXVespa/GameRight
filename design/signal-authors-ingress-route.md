# The Author's ingress route (GR #1730)

Status: current plan
Read when: signal — The Author's ingress route (GR #1730)

The Author's own ingress stands in `domainingress/`:
a separate route inside the livestream work, as the
design of record carries it — her input processed into
safe and condensed output, displayed only while the
livestream is running. It is not one of the three
signal ingress points and it writes no state about the
house's work: its one write is the display record of
her word, a row in `sanitized_texts`, the separate
table she directed — carrying the ref of the ledger
entry the text was generated upon — which the page
reads in place of the source rows. The route is not a
page control, and nothing in it sets the livestream's
state: the display read takes the viewing state as it
is given, and off means absent — the rows are not
returned at all.

The processing is three acts, in order. The
**safety screen** runs on the input as it enters and
again on the gist before it is stored: a
closed set of credential-shaped pattern classes,
matched mechanically, each match replaced by a marker
naming its class — a matched value is carried nowhere,
not even into the processing's own record, so a
credential-shaped string reaches the stored text by
neither path. The **ambiguous-case check** runs over
the input, as it arrives — the screened input, before
the gist touches it: a general check for the closed
figure-flags set the schema enforces on the row
(`domainschema.FIGURE_FLAGS`), one table row per flag,
the 🤦 its first member (`facepalm`) and not its
purpose. The check stands on the input by the Author's
ruling (GR #2422, 2026-12-28): it first stood over the
processed output, and a gist that dropped the marker
silently un-landed the flag; on the input, nothing a
condensation does can un-land it. Detection stands at
processing; the flourish effects stand at display, the
page's act, wired from the row's flags and the read
layer's figures accounting, a count over the rows
carrying a value. No separate watcher exists for the
check — the route's one write act is the whole path,
which is the cure for the retired facepalm poller's
form (GR #1566). The **gist** is the condensation in
the design's form: one constrained call per message,
one line out, length-capped at the gist's word cap —
the line the route stores and the page displays. Her
fidelity waiver for this output stands — an
abstraction is acceptable, it needs only to tell
viewers what is happening(ish). Two condensers stand:
the extractive clause condenser — TextRank over the
message's clauses under the cap, deterministic, every
word of its line standing in the input — is the
route's standing form, on the experiment's evidence
(GR #2422: the strongest standing candidate over the
test set in her register, holding the cap on every
specimen and inventing nothing); the model condenser
— a small local model under the design's fixed
prompt, one call per message — stands built beside
it and is engaged only where a caller names a model
(the receive's `--gist-model`), the model choice
hers, her eyeball the bar, and no silent fallback
standing between the two. The sentence extract the
route first stood on (whole sentences under a 48-word
budget) is retired with this form: the gist is its
replacement, not its neighbour.

The write stands in the domain layer's discipline:
one input, one transaction, the row inserted and
`pg_notify` fired inside it on the domain channel with
a key payload, delivered at commit — and the read
layer's presentation trigger stands on the table
beside it, so a landed row wakes the prepared state's
refresh, the received-message notice the page's
viewers stand under. A redelivery of the same ledger
entry writes nothing and fires nothing: the standing
row is that entry's record, and reprocessing is not a
route act.

The consumption (slice C) stands at the serve. The
prepared state is composed without a viewing state,
and the livestream mode is one — stored nowhere, set
by nothing in the layer — so the texts do not stand
inside the composed document: the serve's
credentialed state answer carries them as a sibling
member, `texts`, joined at the send beside the
document as the samples series stands, read through
this route's display read under the viewing state the
reader states (`livestream=on` in the read's own
query, stated by a surface that already holds the
credential the write routes check). Off means the
member does not stand — absent, not empty. The
conditional read's validator versions the prepared
document, not the mode-stated answer, so a mode-on
read is never answered by a mode-off validator. The
public document never carries the bodies: it is the
stored projection, its member list closed, and a
public read naming the parameter behaves exactly as
one that does not — no switch stands on the public
read in any form, and no control surface stands
anywhere in this course; the gist route feeds the
livestream's display, and control remains forbidden
on the page in every form. The page's own drawing of
the member — the ticker, the flourish effects — is
the page course's act under the reimagining
(GR #2020), fed by this layer half and not pre-drawn
by it; the per-tool display forms (slice D) stand
unforeclosed.

What this build does not carry: the live deployment
— the deployment's own cycle adopts the landed code
in its standing form, and the live acceptance reads
the layer through the serve's reads as the earlier
slices' did.
