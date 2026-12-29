## The human operator

A profile with `operator: human` declares that the
operator of this profile's share of the tree is a person,
not an agent session. The work is the same work: the same
routes, the same steps, the same standing files. What
changes is the voice of the generated surfaces, because a
person does not need to be told what an agent is or how
one boots:

- instead of the setup doc, the starter generates
  `protocol/operator-<name>.md`: the route's steps in
  operator voice — second person, commands as things you
  run, the profile's facts as *your* start, *your* standing
  files, what you may do without asking, and what is not
  yours to decide alone. The machinery that exists only for
  agents (incorporation frames, profile switching, the
  claims on work) is named there as not applying to you —
  stated, never silently carried over;
- the router row in the agents file names you — "You, the
  human operator" — and points at the operator doc;
- the incorporation frames a human profile declares use
  operator wording where they speak of the profile's own
  body. Their claims of origin stand byte-identical: the
  drift check reads them to recognise a frame;
- the declaration itself records the fact
  (`operator: human` under the profile), so the drift
  check judges the operator doc like every other generated
  surface, and an operator file standing without a human
  profile behind it is a leftover.

Agent profiles render exactly as they always have — the
human voice is a second rendering of the same declaration,
not a fork of it. The bundled skills follow the same
split: `gameright doc skills --operator human` prints a
skill for the person working by hand ([skills](../skills.md)).
One shipped example profile, `human-operator`, rides the
local route in operator voice.

**Grok is the worked example.** The Grok-specific material
the demo repo carries — the x.ai setup steps, the `.grok/`
config and hooks, the `bot/<flow>` branch naming, the
Maintenance persona — is profile data for two profiles
(Grok Build over Local, Grok Bot over Cloud), never
template text: the route protocols are written once, in
generic capability language, and the generation renders
each profile's files from its route plus its facts. The
starter ships the Grok profiles (and OpenCode, whose demo
addendum is the addendum shape's evidence, and Claude,
whose frame is its project instruction file) as example
profile data: a tree receives one only when it is named
with `--agent` or declared in the tree itself — never as
a default in every tree.
