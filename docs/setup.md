# Setup — external deps are required, not optional

Status: current
Read when: external dependencies or proving a machine is set up

Part of [GameRight](../README.md). Machine setup is the other
half of [installing](install.md): the packages come from PyPI
— into the project's own environment, per install.md's
environment rule — and the programs they shell out to do not
come from PyPI at all.

The tools shell out to external programs, and those programs are part
of the setup, on the same footing as checking out the repo: without
them you get silent test skips and confusing failures. They are
declared per toolset — each toolset's own
deps fragment set, bundled inside its package, with
[`deps/`](../deps) at the repo root carrying core's manifest
and [deps.md](core/deps.md) carrying the field reference — what each
one is, which commands need it, how it is found, and how to get it. `gameright prove deps` aggregates
the manifests of the toolsets actually installed and judges that
install, so the list below is the full install's; a partial install
is only ever asked for its own toolsets' deps. A tree may carry a
deps declaration of its own at its root — its own machine facts, in
the same format — and the command run in that tree judges the carried
manifest merged with the toolsets' declarations. The required ones on a
full install:

- **Python 3.11+** and **git** — the CLI itself, `look changed`, and
  the changelog checks.
- **ffmpeg** and **ffprobe** — `gameright media clip`; the media tests skip
  without them.
- **Godot 4** — the prove gates, `shot capture`/`flow`, and
  `ship export`. Found via `--godot`, `$GODOT_BIN`, PATH, or a pinned
  install under `~/.local/share/godot/`.
- **Tesseract OCR** — `gameright shot ocr` reads shot text with it and
  rates the read; a missing Tesseract fails the command in plain
  words, never a silent skip.

Optional deps (only the named commands degrade): **xvfb-run** for
display-mode runs on headless Linux, **fc-match** (fontconfig) for
caption font lookup, **Pillow** for `media clip mark`, and a desktop
**viewer** (xdg-open / open) for `shot show`.

Setup is finished when the check says so:

```
gameright prove deps
```

The gate keeps failing while a required dep is missing, and
setup is not finished by its measure — but a missing dep
blocks only the commands that name it, each failing in plain
words when run. A project that uses none of them records the
absence in its setup record as a deliberate skip and
proceeds, re-running the gate when the machine changes.

| Job | Open |
| --- | --- |
| Starting a project: the setup starter | [starting-a-project.md](setup/starting-a-project.md) |
| Scenario profiles: a setup carries what its scenario needs; and the scenario census: every posture, dispositioned | [scenario-profiles.md](setup/scenario-profiles.md), [scenario-census.md](setup/scenario-census.md) |
| The engine fact: a declared fact beside the scenario, the posture, and the Understand web search; and the platform fact: the platform the tree serves | [engine-fact.md](setup/engine-fact.md), [platform-fact.md](setup/platform-fact.md) |
| Which agents: routes | [which-agents-routes.md](setup/which-agents-routes.md) |
| The checks in CI, the coupled form, and guard-gated jobs | [checks-in-ci.md](setup/checks-in-ci.md) |
| Keeping generated surfaces fresh, and the PR sweep and claims sweep workflows | [generated-surfaces-fresh.md](setup/generated-surfaces-fresh.md) |
| A seat's tree venv: built cold | [seat-tree-venv.md](setup/seat-tree-venv.md) |
| The hook estate: the runtime hooks carried in the repos, installed by the setup act | [hook-estate.md](setup/hook-estate.md) |
