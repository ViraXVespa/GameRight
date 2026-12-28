## Full setup for a non-Godot (Python-package) project

**The same tier, the other shape.** Everything above is the
full tier written for a Godot game. A project with no engine
— a Python package, the shape this section is written for —
adopts the same tier with the same meaning: complete
incorporation, no partial configuration. What changes is
which pieces exist. The design system, the roadmap, the
tasks, the changelog discipline, and the CI wiring are
engine-free and are adopted wholesale exactly as above. The
pieces that presume a game engine are not silently unmet —
they are **not applicable**, named as such below — and the
one structural move the Godot tier demands, the scripts
move, has a declared stand-in.

This section exists because DepthDriver — a Python package
(the `depthdriver/` package, 164 modules, plus `tools/`,
17 modules) adopting GameRight fully — had no prescribed
shape to adopt to: the full tier as written presumed
`scripts/` and `.gd` files (issue #132). What follows is
the shape it adopts to. attrs, the worked example of
[non-godot.md](../non-godot.md), satisfies it today; the
completion checks at the end were run against both trees
when this section was written.

| Job | Open |
| --- | --- |
| What full setup adds for a Python-package repo: the docs move, the code_roots declaration, the code map, the roadmap, the doc surfaces, the changelog discipline, and file-cap | [full-setup-non-godot-what-it-adds.md](full-setup-non-godot-what-it-adds.md) |
| What is not applicable to a non-Godot project, the completion checks that say full setup is done, and the payoff and cost | [full-setup-non-godot-not-applicable-and-completion.md](full-setup-non-godot-not-applicable-and-completion.md) |
