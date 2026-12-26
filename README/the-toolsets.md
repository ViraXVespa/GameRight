## The toolsets

| Distribution | Kind | What it's for | Docs |
|---|---|---|---|
| `gameright-core` | generic | The foundation: the CLI itself, the federated registry, the contract kit, generation, the deps and changelog machinery, the MCP server, `setup ci`/`setup starter`, and the status packet | [docs/core.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/core.md) |
| `gameright-look` | generic | Context packets and the find batch: look things up without dumping files | [docs/look.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/look.md) |
| `gameright-prove` | generic | The static checks and the diff-driven prove umbrella (the Godot runtime gates live in `gameright-godot`) | [docs/prove.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/prove.md) |
| `gameright-doc` | generic | The writing commands: patch, task, tunable, code-map, roadmap, prune | [docs/doc.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/doc.md) |
| `gameright-media` | generic | ffmpeg clip edits (with the compose layer) and placeholder SFX | [docs/media.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/media.md) |
| `gameright-img` | generic | The image commands over the imglib library, folded into the same distribution | [docs/img.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/img.md) |
| `gameright-signal` | generic | The excludable movement-signaling module: the domain system a new setup stands up, with the append-only journal of movement events as the prior generation standing for uncut deployments; the router that turns movement into signals, and the reconciler | [design/signal.md](https://github.com/ViraXVespa/GameRight/blob/main/design/signal.md) |
| `gameright-godot` | Godot | The Godot halves of look and prove, the runtime gates, the lint writers, the ship group (release exports: Pages and itch.io targets), and the godot-qa kit, folded in | [docs/godot.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/godot.md) |
| `gameright-godot-shot` | Godot | Screenshots and image evidence through the shot protocol | [docs/godot-shot.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/godot-shot.md) |
| `gameright-signal` | generic | The excludable signaling module: the domain system a new setup stands up, with the append-only journal of movement as the prior generation standing for uncut deployments; the router that turns movement into signals, and the reconciler — adopt it per repo or leave it out entire; `gameright-core` never imports it | [design/signal.md](https://github.com/ViraXVespa/GameRight/blob/main/design/signal.md) |
| `gameright` (metapackage) | — | Installs every toolset at the unified version; a pure metapackage — pins only, no code of its own | — |

Installing only gameright-core gives a working CLI carrying core's
own commands; each installed toolset adds its groups, and every
group's `about` command describes the group and lists its commands
from the registry. The full generated reference is the
[command catalog](https://github.com/ViraXVespa/GameRight/blob/main/generated/catalog.md).
