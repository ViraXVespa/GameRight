## Authoring a code-map row

**author-code-map-row** carries what the code map's
landing sync leaves standing. The tick upkeep is
machine-carried now (issue #734): `doc code-map sync`
reconciles the map at landing — a MISSING tick removed,
an UNMAPPED file joined to its folder's owner row — and
`doc code-map check` names that staleness as the sync's
input, failing only on a DUPLICATE. The skill's
province is the authored remainder: derive a new
system's row from the module's own content — what it
declares, reads, writes, and who calls it — never from
its filename, and write the row in the map's own form,
by hand — in a tree whose rows stand as fragments under
`design/code-map-rows.d/`, as the new system's own
fragment file, named by its slug — because patch and sync maintain rows that
exist and cannot create one; decide a duplicate's
owner from the same evidence; and place a file the
sync left standing through `code-map patch`. The proof
is the sync and the check both standing PASS with
mapped equal to scripts. Version 1, which carried the
upkeep whole, was measured before it shipped, under
the same acceptance discipline as the Prove setup
skills: on a fixture tree carrying a stale row and an
unmapped module whose name misleads, the agent given
only the skill finished in 5 steps against the
no-skill control's 14, both maps correct against the
tree; the runs stand in the corpus below, and the
coverage record names version 2 unmeasured until the
corpus re-measures the reduced text.
