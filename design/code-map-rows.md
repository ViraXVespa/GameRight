# Code map — the authored rows

Status: index
Read when: authoring a system's placement — the rows are decisions

This file is the code map's **source head**: the authored
placement table's prose and header, standing committed. The
rows themselves stand as fragments — one file per system under
`design/code-map-rows.d/`, named by the system's slug (the name
before any ` — ` gloss, lowercased, non-alphanumeric runs
collapsed to one hyphen) — and every reader of the rows composes
head and fragments into the one table (the composition stands in
core's found layer). The map itself (`design/code-map.md`) is
the composed table's render against the live tree, produced by
`gameright doc code-map sync` at the Pages publish and on
demand; the render stands unversioned, is never edited by hand,
and is published at
https://viraxvespa.github.io/GameRight/design/code-map.md.
Author a row in its fragment — `gameright doc code-map patch`
writes the fragment — and let the render reconcile the rest.

A system is one capability with a door in
`design/routes.yaml`. Each package keeps a row under its
package name (`gameright-core` and the others) for the
package's shared base and its `tests/` suite; board records
and labels name those slugs. The root suite row claims the
tests at the tree's root that no package holds (issue #1008).

After the system name, a row names the door job or jobs it
serves. A split system is ticked as its facade folder
(`statuspacket/`), an unsplit one as its `.py` file, so a
split that turns `x.py` into `x/` without updating its row
fails the check. A folder tick covers every code file under
it; a bare basename tick sits in the folder of the full-path
tick before it. `gameright doc code-map check` diffs these
rows against the live files: a code file no row covers is
UNMAPPED, a ticked path that does not exist is MISSING, a
file in two rows is a DUPLICATE. Every row has a join
decision: the `systems:` list of the door that owns it.
A file whose folder exactly one row claims joins that row
in the render by derivation, so a routine file addition
needs no edit in any fragment; a placement only a decision
can settle — a new system's row, a file in a folder no row
or two rows claim — is authored in its fragment, and the
check fails it until it is.

| System | Live files |
| --- | --- |
