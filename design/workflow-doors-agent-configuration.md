# The agent-configuration doors

Status: current plan  
Read when: the design of the doors that declare how agents are set up — agent-routes, conventions, skills

Three doors declare the configuration an agent works under. Their shared design: **configuration is declared data, read by the machinery, judged by checks** — never a habit carried in a brief.

## Agent-routes

The agent-routes door (`docs/routes.md`) declares an agent's route: its capabilities, its preset, its classification. The design: four capabilities name what a surface can do; three presets (Local, Cloud, Web) name the standing combinations; classifying an agent is reading its surface against the capabilities, not asking it. A project declares its routes in its routing table (`requires:`, per surface), so what a cold start reads is a declared set with a budget — the route is data the boot check can judge, and a route that drifts from its declaration is named by the drift read (`routestanding`, `routedrift`) rather than discovered by a failed session.

## Conventions

The conventions door (`docs/conventions.md`) is one body of standing rules, read whole: `jobs: {}` by design, because work is governed by it, not divided by it. Its design rule is about itself: a convention stands in exactly one place, and a superseded convention is struck, not left standing beside its replacement — conflicting commands side by side are self-sabotage. The door's indivisibility is the point: a reader who takes the conventions in parts has not taken them.

## Skills

The skills door (`docs/skills.md`) carries the bundled agent skills: the task guides a seat loads for a kind of work. Its design: a skill is loaded by name for the work it governs (loading is a routing act, keyed like a door's); skills compose into packs, tested singly and as packs; step languages give a skill's steps a typed form the flow machinery can read; placement is machinery (`skillplace`, `skillregistry`, the pins), so which skills stand where is a declared state, and the refused-route guard (`skillguard`) names the routes a skill must not take. A skill is a playbook, not a permission: it carries how work is done, never an authorisation the work did not otherwise have.
