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

The processing is three mechanical acts, in order. The
**safety screen** runs on the input as it enters and
again on the condensed output before it is stored: a
closed set of credential-shaped pattern classes,
matched mechanically, each match replaced by a marker
naming its class — a matched value is carried nowhere,
not even into the processing's own record, so a
credential-shaped string reaches the stored text by
neither path. The **condensation** is light and
deterministic: whole sentences kept in order under the
route's declared word budget, a single over-budget
sentence trimmed at a word boundary. Her fidelity
waiver for this output stands — an abstraction is
acceptable, it needs only to tell viewers what is
happening(ish) — so the condensation is an extract,
not a paraphrase, and no model stands in the route.
The **ambiguous-case check** runs over the processed
output: a general check for the closed figure-flags
set the schema enforces on the row
(`domainschema.FIGURE_FLAGS`), one table row per flag,
the 🤦 its first member (`facepalm`) and not its
purpose. A marker the condensation or the screen
removed lands no flag. Detection stands at processing;
the flourish effects stand at display, the page's act,
wired from the row's flags and the read layer's
figures accounting, a count over the rows carrying a
value. No separate watcher exists for the check — the
route's one write act is the whole path, which is the
cure for the retired facepalm poller's form (GR
#1566).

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

What this build does not carry: the live stream and
the live deployment — the cutover (GR #1769) stood the
new layer up live, and wiring this route into the
livestream work's own machinery is beyond this build,
untouched.
