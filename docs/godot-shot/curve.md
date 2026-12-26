# `gameright shot curve`: the playtest curve

Part of [the shot group](../godot-shot.md).

The demo's perf curve returns as `shot curve`. It reads run records from a
SQLite playtest db and prints four slices (floor/cycle, weapon/skill,
weapon/floor, combat affix) plus the level-gap and death-delta histograms.

`--config FILE` names a JSON config: `db` (the SQLite path), `table` and
`body_column` (where each run's JSON body is stored), optional `fields`
(renames of the run fields, defaults are the demo's names), `death_values`,
`weapon_skills`, `weapon_slot` and `combat_stats`. `--db FILE` overrides the
config's db. A missing config or db, or a table or column that cannot be
read, fails plainly and says nothing was read. The db is opened read-only.
