"""The signaling fit suite's notes, part 1 (moved from the
module docstring of tests/test_signaling_fit.py, issue #1942)."""

# """The signaling page's fit, proven by a script (#951).
#
# The Author's finding of 2026-12-17 — "You had to scroll to
# see this but somehow didn't figure out that's unacceptable."
# — is answered by the fit: the whole tree (the Orchestrator
# at the top, the desks dealt into grouped rows and offset
# vertically — GR #1350's reimagined layout, never a
# horizontally aligned line — each desk's workers arranged
# under it by the stacking law over the desk's whole sequence,
# the GPU branch) stands on the screen at once, scaled
# by a view transform, and the tree region never scrolls in
# either direction. That promise is proven here by rendering
# the generated page in a real browser at a phone's size
# (360x800 CSS px — 720x1600 device px at DPR 2, the
# Author's screen target) against a live-shaped set —
# several desks, a tall column, the GPU branch standing —
# and asserting the rendered facts:
#
# - the tree region's scroll size does not exceed its client
#   size in either axis (test_tree_region_never_scrolls_at_
#   phone_size) — a future form that quietly reintroduces
#   scrolling fails this suite instead of reaching the Author;
# - every node's rendered box stands inside the tree region;
# - the fit engages on the tall set (its scale is below 1)
#   and recomputes smaller when the set grows, and again when
#   the viewport changes — the places never move, the view
#   transform does;
# - the page itself never widens or lengthens past the
#   viewport — no list sections stand in the page's order
#   at all (the re-derived §6, #1207, as cured by #1219):
#   the scene and the dock are the whole page, the status
#   indicator floating at the top right;
# - the flyout opens at its node under the fitted coordinates
#   and stays inside the viewport;
# - the GUIP phase bands order a desk's sequence in the
#   loop's order — a stated phase and a derived one standing
#   in the same band, a later band after an earlier whatever
#   the start order was — and the flyout names each worker's
#   phase with the kind of read it is, stated or derived
#   (issue #1079);
# - the controls stand in the bottom panel's dock — the
#   monitor panel, the settings surface, and the one-row
#   monitor bar carrying the monitor widgets and the
#   gear, in the re-derived order — and work from there:
#   the gear opens the settings surface, its depth bar
#   changes the depth, its switch wakes the motion the
#   page loads without, the widgets open and stage their
#   panels — while no header stands to carry any
#   of them and the fit still holds (issue #1080:
#   everything except the main panel inside the bottom
#   UI controls, the Author's spec; re-derived by #1167,
#   founded again by #1207, cured by #1219);
# - the dock's own width at the Author's screen target
#   (720x1600 device pixels, rendered at a device pixel
#   ratio of 2 — a 360x800 CSS viewport, captures at
#   device pixels and layout measured in CSS pixels):
#   every control in the bar stands inside the viewport's
#   width, in both states of the panel. The bar's five
#   controls carry a min-content floor wider than the
#   phone; the assertion stands as the re-founded
#   build's requirement (issue #1196) — the interim page
#   fails it by the recorded measurement, and the form
#   that met it in this seat (the depth bar on its own
#   row at phone width, the toggles sharing the row
#   under it) stands named on the issue's face as
#   the rebuild's input;
# - the monitor panel stands collapsed on load at phone
#   size (the re-derived §6.2, #1207 — on the ground of
#   her finding #1165, "There shouldn't be any tiles"):
#   the bar's widgets stand with the counts exact, the
#   panel shut; the reader's tap on a widget opens the
#   panel on that monitor, a tap on another swaps the
#   selection, a tap on the selected expands it — the
#   chart labelled, the scrub reading the count at the
#   dragged moment — and Back unwinds the stages in
#   order, collapsing the panel into the selected
#   monitor's widget, which becomes the resting bar's
#   identity; the fit holds in every state of the panel;
# - the movement figures state the journal's own rates
#   exactly, over the stated window: the last hour's
#   counts where the hour moved, the last day's rates
#   where it did not, and no figures at all over an empty
#   journal (issue #1081);
# - the current work stands in the scene and its flyouts
#   (#1081's direction in §6.3's form): the open set as
#   nodes — a lined worker's flyout carrying its own
#   line, a line-less worker's the reference its record
#   carries, each naming its desk and phase — and a
#   finished worker nowhere, on no node and in no list;
# - the door bands group a desk's workers by their standing
#   door — composing with the phase bands (door first, phase
#   distance within the door's band), a door-less worker
#   ungrouped after the named doors, each desk's doors its
#   own — under a label standing at the band's head, and the
#   flyout names a grouped worker's door; under a deep fit
#   the labels thin in the fit's order while the banding and
#   every place stand (issue #1162);
# - each desk's whole banded sequence arranges by the
#   Author's stacking law (issue #1177, her rendering;
#   the whole-sequence form is #1219's cure): the drawn
#   rows for the sequence's count — 1 through 11, the
