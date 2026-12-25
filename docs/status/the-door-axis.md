## The door axis

Beside the roadmap, the packet reads the repo's own map —
`design/routes.yaml` and, where the repo carries one,
`design/code-map.md` — through the same transport as the
roadmap read (the default branch in github mode, the
configured checkout otherwise), and derives an address for
every work line the repo's section carries (issue #1228).
The witnesses are the derivation grammar's own, in the form
this read can see: an issue's address comes from the
derivation record standing in its body — `Row (predicted):
<row>` joined to its door through the routes' declared
`systems:` join, `Row: none — door:<name>` naming a door
outright, `Row: none — <reason>` naming an exception class
that stands as the line's area — and a PR's address is
measured from its files, the majority code-map row's joined
door, or the door whose own doc the PR amended. A record
naming a row or a door the map does not declare is a miss:
the line stands unaddressed and the axis lists the miss,
naming the issue and what it named. The counts partition
exactly — every counted line lands under one door, one
exception class (a declared doorless row counts under
`doorless`), or the unaddressed remainder — and the axis
carries its map's provenance (`map`: the transport, and in
github mode the two files' blob shas), so which copy of the
map the addresses derive from is part of the packet.

The axis is additive: a repo GitHub (or its checkout) shows
carrying no `routes.yaml` carries no `doors` section and no
note — it simply has no map — and a map read that fails
earns a note on the section, never a failed read and never
a held watermark. A repo carrying routes but no code-map
derives door records and doc-file doors; its row records
stand unaddressed, there being no declared rows to judge
them against.
