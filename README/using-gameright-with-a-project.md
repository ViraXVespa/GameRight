## Using GameRight with a project

GameRight is installed tooling, not vendored code: a project
adopts the changelog discipline, the `design/` and `tools/data/`
surfaces the commands read, and — for Godot games — the shot
protocol its driver must implement. There are two starting
points, by where the project stands:

- **A brand-new project** starts on
  [docs/game-setup.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/game-setup.md):
  its opening section is the ordered route from an empty
  directory, each step in order and each step's page named.
  That page also describes the end state the route produces,
  section by section, including where DepthDriver's remit
  begins; most of its surfaces are engine-free, and
  [docs/non-godot.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/non-godot.md) covers the portable path
  on other engines.
- **A game repo that already exists** — its own layout,
  changelog, and history — starts on
  [docs/adopting.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/adopting.md),
  the incremental path: GameRight added file by file, nothing
  restructured.
