# The domain serve (GR #1769, GR #1813)

Status: current plan
Read when: signal — The domain serve (GR #1769, GR #1813)

A deployment declaring `domain_init` serves on the
domain layer through its own composition —
`serve_domain` in publish.py, with its own handler.
The webhook intake writes through the write side; the
token publications route to the domain writers by
type, every unmapped type named in the answer; `/state`
answers the read layer's prepared document;
`/pr-verdict` composes from the read layer; `/claims`
and the deliveries routes compose from the domain
tables; `/health` answers the domain layer's standing
alone; and the journal-bound reads (`/feed`, `/tail`)
answer with the retirement named, as a signpost, not
a store. The presentation refresher stands in the
serve's process, woken by the read layer's own change
notices.

No journal stands in this composition (GR #1813). The
first form (GR #1769's landing) opened the journal
beside the domain layer in one process, and the
cutover's switch found the two layers claiming the
same names in one schema — the journal's open
re-standing its projection over the read layer's
views. The defect's statement is the Author's: the
old system was still in place. The journal leg carried
nothing the domain serve needs — every route already
branched to the domain layer, the watch and alias
books fed an append path the mode never took, the
pumps restated a retired store, and `/health` vouched
live for that store's standing — so the cure is a
scrub, not a truce: the domain serve opens no journal,
stands no projection, and contains no path that can
stand the old system up. The journal serve then stood
whole as its own composition and its own process, the
old system's remaining home in the deployments that
had not cut over; the Author has since retired that
composition too (GR #2024) — GameRight's serve
supports domain deployments only, and the command
surface refuses a deployment that does not declare
the domain layer rather than dispatching to the other
form. The domain serve is the one composition a setup
can stand up.
