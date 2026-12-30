# Livestream Mode

Status: current plan
Read when: signal — Livestream Mode

The board's **livestream mode** (#1082, the Author's ask:
off by default, hers alone; while on, the page
carries her direction as events, never raw chat text)
stands on a layer event of its own: the **direction
event**, `principal.directed`. The deployment's declared
principal — the Author — directs a desk or a worker at a
piece of work, and the event states who she directed
(a desk in `sub_contact`; a worker in `worker`, where the
direction was aimed at one), at what (the work's
reference in `refs`), and a summary of the direction in
the event's `line`. The summary is **authored by the
desk that received the direction, at the act of
receiving**, in the viewer line's own discipline — at
most 15 words of plain language — and it is never raw
chat text and never extracted from chat text by a model:
a direction no desk has stated in summary form is not in
the layer at all. The form is enforced in the envelope
at every door: a direction event naming no directed
party, carrying no work reference, or carrying no
authored summary is refused in plain words rather than
recorded half-stated. A desk records a direction through
the publish route (`gameright signal publish
principal.directed --desk ... --issue-ref ... --line
"..."`, to an endpoint or straight into the layer) or
through the emit form, whose act derives the record
and publishes it through the serve's signed route into
the layer in the act itself, under the desk's own name
(GR #2820 — no file and no poller stands in the carry).
One standing is named plainly: the live deployment's
readers run the published package, so a direction
record's carry into the layer rides the deployment's
package upgrade in the release flow (#1139), the gate
the phase and door carries ride — the record itself
stands in the layer from the act of recording.

**Recording is not gated by the mode.** A direction is
recorded when it is received, whether or not any page is
watching: the layer is the house's record, and its
completeness does not depend on a viewing state. The
mode gates only the page's carrying, and **no control
on the page sets it**: no button, no parameter, no
switch, and no stored state — the mode's activation is
by the Author's route alone, in whatever form she
states when she states it, and until a viewing stands
under it the mode stands off in every viewing the page
serves. The naming's history stands in three of
the Author's findings: #1168 (her finding of
2026-12-18: "And a visible livestream button...
Meaning other people can turn on livestream mode
instead of just me") took the public control off the
page whole, and its cure set the mode by the page's
own URL — the `livestream` query parameter; #1400 (her
ruling of 2026-12-19: "Did you make the livestream
mode enableable to anyone (instead of a local toggle)
again?") named that route a public switch in its turn
— a parameter anyone can append to a public URL is
enableable by anyone — and set the mode by a switch in
the page's settings surface, its state held in the
visitor's own browser storage; #1449 (her correction
of 2026-12-19: "Bro. I specifically told you twice not
to make that accessible through the page at all.")
named the switch the control's third form — a switch
on the public page is a control on the public page, in
whatever surface it stands — and the control stands
removed whole. The parameter now enables nothing: a
URL carrying it behaves exactly like a URL without it.
The storage key the switch's form read
(`signal-livestream`) is inert: nothing in the page
reads it, and a value a browser still holds under it
sets nothing. Nothing else turns the mode on — no
event, no default, no link, and no other surface does.
The mode is a viewing state, not a lock, and the
naming claims no more for it: the layer and
its feed stand as they already stand, public as the
plan states. While the mode stands on, the page
carries direction events **live**: an event stands in
the moves only where its moment is at or after the
moment the mode was set in that viewing, so direction
recorded while the mode stood off is never
retro-shown — the mode is a livestream, not an
archive. A fresh direction
travels to its recipient on the tree as it arrives, the
way a worker's update travels to its worker. In the
moves a direction event stands in its own colour and
mark, its authored summary as its line, its meta naming
who was directed and at what. With the mode off the page
carries no direction events and shows no placeholder
for them: off means absent. Direction events are not
movement of any item — they fold into no item's state,
no desk, and no worker on the board; they stand beside
the movement, as the principal's word, or they do not
stand at all.

The app screen's text joins the board through the
**activity poller**: an agent-mediated poll of the
runtime's activity records — the store the Muse app's own
activity screen reads — on a named five-minute
cadence. The poller reads, for each worker standing in
the layer, the screen's newest action: its generated
title, and its thread's status title. The join key is the
layer's own worker id, exactly — the activity record's
agent id is that id, and no lineage mapping stands
between them. The carriage is one event, **`worker.screen`**,
published through the deployment's publish route under
the worker's desk: provenance `observed`; its summary is
the screen's newest action title, passed through the
relay screen under its cap (a title carrying a credential
shape relays as a stated withholding, never as itself
with holes); its refs carry the thread's status title and
the action's status; its source record carries the
action's and thread's own fields. The text is the
runtime's **generated presentation** of the work, stated
as such wherever it stands: it is not the worker's
authored line, and it is not the layer's own
`worker.activity` — the session reader's tool-call
supply, which stands untouched beside it. On the board
the screen text joins at the pop-up's text supply
(`popupTextFor`): where it stands **fresh** — its event
within fifteen minutes of the page's render clock, three
poll cycles — it takes the place of the fallback supplies
(the work label, the current activity, the movement's own
summary) and never the place of an authored line, the
movement's or the worker's, which is the worker's own
word for its movement. The worker's flyout carries it as
its own line, beside the authored line and the layer's
activity. Past its freshness window the text ages out
rather than standing as current: the pop-up falls back to
the standing supply, and the flyout's screen line stands
down. Delivery follows the pollers' discipline: a
durable outbox before delivery, per-desk tokens, state
advancing only after the outbox stands, delivery verified
by reading the layer back. The poll itself is an agent
act on a schedule, because the record's inspection
surface is agent-mediated — no script-shaped read route
stands, and the naming claims none.
