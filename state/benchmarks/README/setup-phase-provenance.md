## The setup phase: provenance, snapshots and the full tier

Provenance: each setup result row records the GameRight version and the
SHA-256 of the exact prompt text used, so a later revision of the
published prompt cannot silently change what is being measured. (The full
prompt text is also kept with the setup record in the benchmark work
area.)

After a setup session completes, the runner snapshots its tree as that
tier's golden starting state (`runner.py snapshot-setup --subject
<subject-id> --tier <tier> --from <tree>`, with `--arena-path` when
the tier relocated the path a check needs re-pointed). A golden
lives at `benchmarks/work/<subject-id>/golden/<tier>/`, and its
snapshot record at `benchmarks/work/<subject-id>/golden/<tier>.json`
— the record carries the re-pointed path in its `arena_path` slot.
A golden stands when its directory and its snapshot record are
both present in the work area; the hub checks both before running
cells from it, and reads the check's re-pointed path from the
snapshot record. The suite's
`setup-manifest.md` is the yardstick the hub uses to verify a snapshot is
complete — it is **never** given to the setup agent.

Dependency: setup trials wait for the GameRight release that carries the
canonical prompt and adoption guide (0.1.1). Until it is published, the
suite is complete but unrun — which is why the results record starts
empty.

**The full tier's definition tightened after the first trials
(2026-12-08).** The recorded full-tier setup of the open-rpg-guard
subject authored the design surfaces (routes, code map) but
deliberately left the game's scripts in `src/` — the layout the game
shipped with — recording the move as an open decision in its
`SETUP_NOTES.md`. On that tree `doc code-map check` passed vacuously
(its live-file universe, `scripts/` + `tools/data/`, held no game
scripts) and `prove script-cap` reported every script as a stray. The
project owner's ruling of 2026-12-08: full script and design
organization is part of the full configuration — a partial
configuration is not a full configuration. The adoption guide's full
tier and this suite's setup yardstick
(`subjects/open-rpg-guard/setup-manifest.md`) now define full
accordingly. The 2026-12-08 full-tier rows predate the ruling: their
setup is a partial configuration by the current definition, and the
with-full numbers stand as measured, under this note — they are the
cost and payoff of that partial configuration, and a full-tier trial
under the tightened definition is a new measurement, not a correction
to these rows.

**The yardstick clarified (2026-12-13).** The project owner, on the
full tier: "That always should have been the yardstick, so it's not
actually a change. Mapping out all of the door/job areas should be a
part of that, too. It's not Full if it doesn't do the full setup."
This is the yardstick read as always intended, not an amendment: a
full setup includes size-cap compliance — oversize first-party files
split to threshold as part of the setup, not merely recorded as
findings — and complete door/job-area mapping, routes and code map
over all of the project's real areas, not a subset. The adoption
guide's full tier and this suite's setup yardstick
(`subjects/open-rpg-guard/setup-manifest.md`) now state both.
Recorded rows stand as measured, as under the 2026-12-08 note;
snapshots verified against the earlier wording are re-read under
this one.
