# The agent-configuration doors

Status: current plan  
Read when: the design of the doors that declare how agents are set up — agent-routes, conventions, skills

Three doors declare the configuration an agent works under. Their shared design: **configuration is declared data, read by the machinery, judged by checks** — never a habit carried in a brief.

## Agent-routes

The agent-routes door (`docs/routes.md`) declares an agent's route: its capabilities, its preset, its classification. The design: four capabilities name what a surface can do; three presets (Local, Cloud, Web) name the standing combinations; classifying an agent is reading its surface against the capabilities, not asking it. A project declares its routes in its routing table (`requires:`, per surface), so what a cold start reads is a declared set with a budget — the route is data the boot check can judge, and a route that drifts from its declaration is named by the drift read (`routestanding`, `routedrift`) rather than discovered by a failed session.

**Per-surface protocol configuration (GR #2049).** A surface's protocol set — the agents file, its path file, and the protocols its `requires` names — is derived from the declared setup by the machinery (`gameright.core.surfaceconfig`), in the size-gate configuration's form: one declaration, per-surface effect, machine-checked. `gameright doc routes` serves the derived sets; the boot check (`gameright prove load-graph`) judges the hand-kept boot read set (`boot_max`) against the derivation in both directions — a doc a surface's boot loads that its setup did not select, and a doc its setup selects that its boot set omits, are each named as derivation defects — and names a surface that carries configuration (a `requires` set, `surface_config` settings) with no declared set at all. An instance surface (a named product standing on a shape: the Refactorer, Grok Build's cloud agent) declares the set it runs with an `inherits:` line in its `surface_config` entry, naming the surface whose set it derives.

## Conventions

The conventions door (`docs/conventions.md`) is one body of standing rules, read whole: `jobs: {}` by design, because work is governed by it, not divided by it. Its design rule is about itself: a convention stands in exactly one place, and a superseded convention is struck, not left standing beside its replacement — conflicting commands side by side are self-sabotage. The door's indivisibility is the point: a reader who takes the conventions in parts has not taken them.

## Skills

The skills door (`docs/skills.md`) carries the bundled agent skills: the task guides a seat loads for a kind of work. Its design: a skill is loaded by name for the work it governs (loading is a routing act, keyed like a door's); skills compose into packs, tested singly and as packs; step languages give a skill's steps a typed form the flow machinery can read; placement is machinery (`skillplace`, `skillregistry`, the pins), so which skills stand where is a declared state, and the refused-route guard (`skillguard`) names the routes a skill must not take. A skill is a playbook, not a permission: it carries how work is done, never an authorisation the work did not otherwise have.
