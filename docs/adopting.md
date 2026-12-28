# Adding GameRight to an existing game project

Status: current
Read when: adopting GameRight on a project that already exists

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

| Job | Open |
| --- | --- |
| Try it first: the paste-in trial, the two tiers, and the three rules that apply at every step | [try-it-in-your-game.md](adopting/try-it-in-your-game.md), [the-two-tiers.md](adopting/the-two-tiers.md), [three-rules.md](adopting/three-rules.md) |
| The simple route, steps 1 to 3: install and the deps gate, lookup and prove on the repo as it stands, and the changelog discipline from your next change | [step-1-install.md](adopting/step-1-install.md), [step-2-lookup-and-prove.md](adopting/step-2-lookup-and-prove.md), [step-3-changelog.md](adopting/step-3-changelog.md) |
| Step 4: the starter and the design-doc surfaces, routing in design/routes.yaml, and the code map, tasks, tunables and the protocol folder | [step-4-starter.md](adopting/step-4-starter.md), [step-4-routing.md](adopting/step-4-routing.md), [step-4-code-map-tasks-and-tunables.md](adopting/step-4-code-map-tasks-and-tunables.md) |
| Step 5: shot configuration for an existing Godot project | [step-5-shot-configuration.md](adopting/step-5-shot-configuration.md) |
| The setup record, and the state GameRight keeps in your repo | [setup-record.md](adopting/setup-record.md), [state-kept-in-your-repo.md](adopting/state-kept-in-your-repo.md) |
| What adoption does not require | [what-adoption-does-not-require.md](adopting/what-adoption-does-not-require.md) |
| Full setup (opt-in): restructuring into GameRight's layout, and the non-Godot shape — what it adds, what is not applicable, and the completion checks | [full-setup.md](adopting/full-setup.md), [full-setup-non-godot.md](adopting/full-setup-non-godot.md), [full-setup-non-godot-what-it-adds.md](adopting/full-setup-non-godot-what-it-adds.md), [full-setup-non-godot-not-applicable-and-completion.md](adopting/full-setup-non-godot-not-applicable-and-completion.md) |
| Check your adoption | [check-your-adoption.md](adopting/check-your-adoption.md) |
