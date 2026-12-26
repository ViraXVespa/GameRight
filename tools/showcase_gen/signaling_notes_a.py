# --------------------------------------------------------------------------
# the signaling demo (issues #953, #962)
# --------------------------------------------------------------------------
#
# A Pages surface that renders the signaling journal as the house
# at work: the desks — each by its own colour — their workers
# visualized on the work in their hands, and what is waiting.
# #953 first shipped this home as a movement feed; the Author's
# verdict (2026-12-17) was that a feed is the plumbing, not the
# point, so #962 rebuilt the rendering around the fold: the
# journal folds per item, per worker, per desk, and the page
# renders current state only — never the stream. The tree build
# (2026-12-17, the Author's stated direction on #951) then replaced
# the card view with the tree the reference she sent specifies:
# The Orchestrator at the root, desks as coloured squares under it,
# workers as triangles in shades of their desk's colour, laid
# out by the parentage the journal carries — no parent beyond
# the desk is carried, so three levels is the honest depth.
# Every node wears its name in first paint (the Author's
# correction, 2026-12-17, #951): a worker's name is its own
# label where its record carries one, else the issue reference
# its record carries — standing plainly as the reference it
# is, never dressed as a label — else the plain fallback the
# face has always used; a tap opens its flyout at the node.
# The tree's orientation is the grouped dealing (GR
# #1350, her direction of 2026-12-19, superseding the
# columns form's row and, before it, the horizontal fan
# and the spine's single column): the vendored tidy tree
# lays out each place's inside — a desk's workers stacked
# under their own desk by the stacking law, fed to the
# library as chains — and the layout deals the root's
# children as blocks into grouped rows, each block offset
# vertically past the one before it, so the desks stand
# grouped and offset, never in a horizontally aligned
# line. And the tree fits the
# viewport whole (her finding, 2026-12-17: "You had to
# scroll to see this but somehow didn't figure out that's
# unacceptable."): a fit transform scales the tree whole into
# the tree's area at once, so the tree never scrolls in
# either direction; past the fit's legibility floor the
# tree's prose-like detail thins in a stated order
# (layoutTree's stated order) rather than the tree ever
# scrolling or a place ever moving. Batch B (2026-12-19)
# re-derived the composition on her three directions of
# 2026-12-18: the layout takes the area's whole height
# (the vertical fill, #1234 — the tree no longer stands
# short over dark room when the width binds the scale);
# the graph area repositions and zooms in the
# Theoviralogy graph's camera form (#1239 — the settled
# initial view is the composed scene, and navigation is
# how a reader reaches beyond it, the frame unmoved); and
# the triggers stand placed by function with their
# routing class in each point's own label (#1270 — the
# Boards and Staffing branches and the queue poller's
# place in the lane, stated at TRIG_GROUPS). GR #1343
# then scattered the points through the flow on her
# correction of the branches as a vertical list: the
# branches dissolved, each point standing at the place
# its function belongs — in its desk, in the lane, in a
# chain off the root, or at the root alone — the homes
# and their reasons stated at TRIG_CHAINS. The monitor
# area in the same batch became one area (#1234): the
# three counters and the three traces on the one surface,
# in the bar and in the panel alike. A worker
# stands only while its work is in hand, its state from its
# own lifecycle alone; a desk stands only while it has work
# in hand (her question of the same evening — settled
# movement folds away, and the desk with it); comment
# traffic forms no lines; in-hand lines name the work —
# repo, number, short title. The verifier stands removed
# from the legend until verification movement earns its slot
# back: the journal carries no verification movement to
# name one from. Depth levels Orchestrator / +Desks /
# +Workers govern how much of the tree stands. The working
# state animates (her direction, 2026-12-17, superseding the
# earlier animations-off note for this surface): a worker in
# hand breathes for the whole time its work is in hand, and
# the settings control still offers the same tree, static.
# The GUIP step (#1079, her direction of the same day —
# "we should have them signal their GUIP state and we can
# give them different working animations") then landed on
# that form: a worker's distance down its desk's column
# reads its phase (Gather nearest the desk, Prove farthest,
# banded in the layout's slot walk), its breathe quickens
# and deepens as the loop advances, and its flyout names
# the phase and the kind of read it is — the worker's own
# statement where its lifecycle carries one, the page's
# coarse derivation where none stands, the derivation
# never naming Understand (design/signal.md states the
# field and the derivation both).
#
# The current-work view (#1081, the Author's direction of
# 2026-12-17 16:09 CST: "There's no way to view what's
# currently being worked on. That should fit in those
# panels as well...") stands on that form: a panel with
# the panels, first among them — directly under the tree,
# above Waiting — listing each open worker's work in its
# plain line (the worker's own viewer line; where none
# stands, the reference its record carries; where neither,
# the face's plain fallback), each entry naming its
# worker's desk and phase, open set only: a finished
# worker dissolved into its work and stands nowhere here,
# as everywhere on this page. The movement figures of the
# same direction stand as their own row of monitors in
# the tiles' subpanel at the bottom (the bottom panel,
# below): rates the journal states from its own events,
# over the window every figure's label names.
#
# The door/job groupings (#1162, the step #1080's landing
# record named and the supply #1157 stood up) draw
# on that form: a desk's workers stand banded by their
# standing door — the dispatch batch its desk stated on
# its lifecycle emissions (the envelope's `door` field) —
# a labelled sub-band per door in the desk's own column,
# its workers under their line, the door's name in plain
# words as the dispatching desk stated it. The composition
# is stated in design/signal.md: door first (a door's
# place derives from its earliest standing worker's
# standing order, its name breaking a tie), phase distance
# within the door's band, the slots ordering within a
# phase; a worker carrying no door stands ungrouped in
# its column, the absence the record's, never filled. The
# band's label stands in layout room of its own at the
# band's head and thins with the desk face lines in the
# fit's order; the banding itself never thins. A grouped
# worker's flyout names its door. Live workers carry
# doors only after the deployment's package upgrade in
# the release flow (#1139) — until then the live columns
# stand ungrouped, as they do today, and the groupings
# stand proven on specimens.
# Livestream mode (#1082, the Author's ask of 2026-12-17
# 12:10 CST: off by default, hers alone; while on, the
# page carries her direction as events, never raw chat
# text) stood on that form with a switch in the bottom
# strip's dock until the page batch of 2026-12-18
# (#1168): her finding — "And a visible livestream
# button... Meaning other people can turn on livestream
# mode instead of just me" — took the control off the
# public page whole. That cure set the mode by her route
# alone — the `livestream` query parameter on the page's
# own URL — and her ruling of 2026-12-19 (#1400: "Did
# you make the livestream mode enableable to anyone
# (instead of a local toggle) again?") named the route
# a public switch in its turn: a parameter anyone can
# append to a public URL is enableable by anyone. That
# cure set the mode by a local toggle: the switch in
# the settings surface, its state held in the browser's
# own storage — and her correction of 2026-12-19
# (#1449: "Bro. I specifically told you twice not to
# make that accessible through the page at all.") named
# the switch the third form of the same control: a
# switch on the public page is a control on the public
# page, in whatever surface it stands. The control
# stands removed whole. No control on this page sets
# the mode — no button, no parameter, no switch, no
# stored state: the storage key the toggle's form read
# is inert, and nothing in the page reads it. The query
# parameter enables nothing: a URL carrying it behaves
# exactly like a URL without it. The mode's activation
# is by her route alone, in whatever form she states
# when she states it; until a viewing stands under it,
# the mode stands off in every viewing this page
# serves, and the moment the mode was set in a viewing
# stands as the mode's moment in it. The mode is
# named as exactly what it is, a viewing state
# and no kind of access control (design/signal.md states
# the mode's whole naming). The journal's
# direction events
# (principal.directed: who she directed, at what, and the
# receiving desk's authored summary as the line) are not
# movement of any item — the fold skips them whole — and
# the page carries them only while the mode stands on,
# live: an event stands in the moves, in its own colour
# and mark, only where its moment is at or after the
# moment the mode was set in this viewing, so direction
# recorded while the mode stood off is never
# retro-shown; a fresh one travels to its recipient on
# the tree as it arrives. With the mode off the page
# carries none and shows no placeholder for them: off
# means absent.
