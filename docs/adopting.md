# Adding GameRight to an existing game project

Part of [GameRight](../README.md). This page is for a game
repo that already exists — its own layout, changelog, history,
and habits already in place. It says how to add GameRight
incrementally, what state GameRight keeps in a project file by
file, and what each step costs and pays. ([game-setup.md](game-setup.md)
is the companion page written from the new-project angle: what
a game repo that adopts GameRight from day one looks like —
and its opening section is the ordered route a brand-new
project follows, which points to
[closing-checks.md](../protocol/closing-checks.md) for the closing
checks, with the new-tree expectations stated in place
there.)

Every command, file, and expected result on this page was
verified against the real CLI on a small existing-shaped Godot
project (its own `CHANGELOG.md`, code under `scripts/`, no
GameRight state at all). Where a step's behaviour surprised the
verifier, the page says so rather than smoothing it over.

## Topic pages

| Page | What it answers |
| --- | --- |
| [try-it-in-your-game.md](adopting/try-it-in-your-game.md) | Try it in your game — paste this to your agent |
| [the-two-tiers.md](adopting/the-two-tiers.md) | The two tiers |
| [three-rules.md](adopting/three-rules.md) | Three rules that apply at every step |
| [step-1-install.md](adopting/step-1-install.md) | Step 1 (simple): install, and pass the deps gate |
| [step-2-lookup-and-prove.md](adopting/step-2-lookup-and-prove.md) | Step 2 (simple): lookup and prove, on the repo as it stands |
| [step-3-changelog.md](adopting/step-3-changelog.md) | Step 3 (simple): the changelog discipline, from your next change |
| [step-4-starter.md](adopting/step-4-starter.md) | Step 4 (simple): the design-doc surfaces, and laying the whole system down at once |
| [step-4-routing.md](adopting/step-4-routing.md) | Step 4 (simple): routing in design/routes.yaml |
| [step-4-code-map-tasks-and-tunables.md](adopting/step-4-code-map-tasks-and-tunables.md) | Step 4 (simple): the code map, tasks, tunables and the protocol folder |
| [step-5-shot-configuration.md](adopting/step-5-shot-configuration.md) | Step 5 (simple): shot configuration for an existing Godot project |
| [setup-record.md](adopting/setup-record.md) | The setup record: SETUP_NOTES.md |
| [state-kept-in-your-repo.md](adopting/state-kept-in-your-repo.md) | The state GameRight keeps in your repo — the whole list |
| [what-adoption-does-not-require.md](adopting/what-adoption-does-not-require.md) | What adoption does not require |
| [full-setup.md](adopting/full-setup.md) | Full setup (opt-in): restructuring into GameRight's layout |
| [full-setup-non-godot.md](adopting/full-setup-non-godot.md) | Full setup for a non-Godot (Python-package) project |
| [check-your-adoption.md](adopting/check-your-adoption.md) | Check your adoption |
