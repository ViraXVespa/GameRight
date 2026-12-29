## Generation: the starter renders the declaration

`gameright setup starter` takes the routes as plan inputs
beside the scenario (issue #556's input, when it lands —
scenario selects the module and CI defaults, routes select
the agent-facing files, and neither implies the other):

```sh
gameright setup starter --route local --agent grok-build
```

`--route` names a preset, or a custom route the tree
already declares; `--agent` names a profile the tree
declares, or a shipped example. A profile's route is
declared and rendered with it. From the declaration the
starter renders:

- the **AGENTS.md router table**, with the *Recognize*
  column restored — one row per route and profile, each
  carrying the capability test the demo's path table keys
  on, plus a profile's addendum where one is declared;
- one **path file per route**, `protocol/route-<route>.md`
  — the preset's protocol in generic capability language;
  a custom route's file reuses its nearest preset's
  language with the differing capabilities substituted,
  stated on the file's face;
- per profile, its **incorporation files** — a frame at
  each declared path, carrying the profile's facts and a
  marked owner section for the agent-specific body — and
  its **human-side setup doc**,
  `protocol/agent-<name>-setup.md`: what to set up, what
  the agent may do, and the first message that starts it —
  or, for a human profile, its **operator doc**,
  `protocol/operator-<name>.md`, in place of the setup doc
  (see *The human operator* above);
- per profile that declares a placement, its **placed
  skills**: every bundled skill serving the route the
  placement takes, rendered from the packaged source into
  the agent's native skill form at the declared directory
  — one folder per skill, its `SKILL.md` carrying the
  name-and-description frontmatter the agents' skill
  loaders key on and a provenance comment naming the
  skill, its version, the form taken and the profile.
  Two profiles never share one skills directory: a
  placement names its profile, so one path carries one
  profile's placement, and the starter refuses the join
  in plain words;
- the **Maintenance constitution** when — and only when —
  the tree declares the Cloud route: the constitution is
  the Cloud preset's maintenance charter, absorbed from
  the starter's old unconditional fixture. A tree that
  does not declare Cloud receives no Maintenance doc, row
  or gate.

Generated files are written under the starter's standing
disciplines: compared before writing, never silently
overwritten. A route or profile an earlier lay-down
rendered that the declaration no longer names is reported
as *left standing* by name — starter-owned, never silently
orphaned, never removed by the starter — and the protocol
index keeps naming it, marked as left standing, so the
tree's own load graph stays truthful about what stands in
it.
