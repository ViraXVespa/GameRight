# Gather — assembly (the deterministic packet)
Skill: flow-gather-assembly
Version: 1
Applies when: a flow run reaches the gather step with impl: assembly — the packet is built by the harness, not by a model
Summary: Derive the gather's targets from the task, assemble one packet from the tree's declared sources, and name every source the tree lacks.

The packet is an artefact of the tree, not of a session: the same task over the same tree assembles the same packet, and no model cost is spent building it.

1. Derive the targets from the task text: the systems and areas the work names, refined before gathering — the outcome the task turns on decides what belongs in the packet.
2. Assemble per target with `gameright look context`: the code map, the routes and the declared sources for that target, composed into the step's one packet artefact.
3. Name what is missing on the packet's face: a source the tree does not declare is recorded as lacking — never silently skipped, and never replaced with a guess.
4. Hold the caps: the packet carries what the targets need — the bodies the work will touch, the signatures and map rows around them — not the whole tree. An over-large target is narrowed by refining the target, never by truncating the packet mid-body.
5. The packet is the seed the rest of the flow trusts: downstream steps do not re-gather what it holds. Where the packet and the code disagree, the code wins and the map is corrected in the same change — the disagreement surfaces here, so it is recorded here.
