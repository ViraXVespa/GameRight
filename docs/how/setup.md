# How GameRight Works — Setup


Setup is how a project adopts GameRight. Rather than a repo copying forms by hand and hoping they match, setup generates the starter — the project's design directory and configuration in GameRight's forms — installs the tooling, and proves the install stands, including a warm-venv proof that the environment actually runs.

## Features

- **Starter generation** — a new project's GameRight forms are generated, not hand-copied.
- **Install** — the tooling installed into the project's environment.
- **Warm-venv proof** — the setup is proved by running it, in a warmed environment, not by inspecting that files exist.
- **CI setup forms** — the project's CI is set up in the same stated forms the CI system checks.
- **The guided Grok Build setup** — setup's newest face: a guided form that walks an outside agent runtime through standing GameRight up for itself.

## How it interacts with the other systems

Setup writes a consumer project's `design/` directory and CI from the [design-doc](design-doc.md) and [prove](prove.md) forms — it is the act that puts those systems' shapes into a new project. The CI it writes is the [CI forms](ci-forms.md) system's material.

**Deeper:** [docs/setup.md](../../docs/setup.md) · [docs/game-setup.md](../../docs/game-setup.md) · [docs/adopting.md](../../docs/adopting.md) · [docs/install.md](../../docs/install.md) · [protocol/grok-build.md](../../protocol/grok-build.md)
