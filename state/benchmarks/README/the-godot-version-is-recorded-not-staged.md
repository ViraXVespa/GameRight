## The Godot version is recorded, not staged

Every row names the Godot version the host actually carried
(`--env-godot` on `runner/record.py add`, required on new rows): the
output of `godot --version` on the machine that ran the cell, flavour
included — `4.7.2.stable.steam.ed1daf0bf` is a fact; `4.7.2` alone is
a summary. The version is **read from the host at run time and
recorded, never installed, pinned, or staged by the suite** (the
owner's ruling, 2026-12-13: "That's something that should be tracked
in the benchmarks, not an additional setup step."). The suite has no
Godot staging step: whatever engine the host carries is the engine
the cell ran on, and the row says which. The summary names the
versions a group's rows were recorded under, per arm or tier, and
does not silently pool two builds into one figure. Rows already in
the record predate the field and are not backfilled.

**The engine is the one installed on the machine.** `GODOT_BIN`
names that executable. The tools launch it with the subject
project as the working directory, and pass that same directory as
`--path`. Leave the executable where the install put it. Do not
copy it into the work area, a cell, or a second directory on
`PATH`.

The installed program is the executable plus the files beside it.
A Steam install includes `steam_api64.dll` in that directory.
Those files are found because they sit next to the executable.
The working directory of a run is the project, not the install
directory, so a copied executable does not bring the install with
it. A session that cannot start that copy searches the rest of
the disk, and that search is how it finds the other prompts and
the earlier runs.
