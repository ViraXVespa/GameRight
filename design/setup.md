# Setup

Status: current plan  
Read when: setup's design beyond generation — the starter, standup, scenario profiles, and the CI checks  
Code: `packages/gameright-core/src/gameright/core/` (code-map: `setup`)

Setup is how a machine and a tree become a place the harness can work: the external programs present, the design/protocol system laid down, the CI wired, and the whole proved. Generation — the generated surfaces' paradigm — is the freeze-pull record's subject and stands documented there ([freeze-pull-generate.md](freeze-pull-generate.md)); this record completes setup's design beyond it.

## Core invariants

- **External dependencies are required, not optional.** The tools shell out to programs that do not come from PyPI; without them the failure shape is silent skips and confusing failures, so the deps are declared, aggregated, and judged like any other part of the setup.
- **A setup carries what its scenario needs.** Setup is guided by the project's usage scenario, recorded as data; a tree is not taxed with machinery its scenario does not use.
- **The lay-down finishes passing.** The starter's run ends with the tree passing its own checks; a setup that leaves the tree red has not finished, whatever it wrote.
- **Generated surfaces come from their owning commands**, never from static starter text — the starter lays down sources and declarations, and the renders render.

## The parts, and where they live

- **The starter and standup** — [setup-starter-and-standup.md](setup-starter-and-standup.md): the lay-down of the design/protocol system, its modules, setup proof, and the install check.
- **Scenarios and CI** — [setup-scenarios-and-ci.md](setup-scenarios-and-ci.md): scenario profiles as recorded data, the generated CI, and the deviations form.

## Jobs

| Job | Open |
|---|---|
| The starter and standup | [setup-starter-and-standup.md](setup-starter-and-standup.md) |
| Scenarios and CI | [setup-scenarios-and-ci.md](setup-scenarios-and-ci.md) |
