# Static checks

Status: current plan  
Read when: the static checks' design — the catalogue, what each check judges, and the diff-semantics detectors

The static checks judge the tree against its own claims, without executing the product. Each check is a headless command with an exit code, answering in the RESULT grammar, and each names its ground: the source it reads, the expectation it judges, and the failure classes its verdicts carry (drift — a derived surface no longer matches its source; claim — a doc's claim disagrees with its own record; stale — a surface names a superseded or retired thing).

## The catalogue

- **Contracts** (`contracts`): the surfaces' declared contracts hold — the forms other tools rely on are as they declare themselves.
- **Catalogs** (`catalogs`): the generated catalog and job index match the registry they render from.
- **Load-graph** (`loadgraph`): the tree's load graph is as declared — what loads what, with no undeclared reach.
- **Floor-check** (`floorcheck`): the tree's floor — the minimum shape a working tree must stand in — holds whole.
- **Word-ban** (`wordban`): the tree's banned words, declared in `design/word-ban.toml` with a plain working reason per entry, appear nowhere they are judged.
- **MCP parity** (`mcpparity`): the MCP surface and the CLI surface name the same commands with the same shapes — one registry, two surfaces, no divergence.
- **Message-scan** (`messagescan`): outbound message surfaces carry nothing the tree forbids them to carry.
- **Facade-graph** (`facadegraph`): the facade graph — which facades may reach which — holds as declared; a wrong-way reach is named.
- **Boot checks** (`bootcheck`): the boot chain's read set stands within its declared budget; a boot doc that routes its reader past the budget fails here, which is the point — the boot cost stays visible and capped.
- **Selftests** (`selftests`): the harness's own selftests pass — the checks' machinery judged by its own standard.
- **The load audit** (`loadaudit`): what a session loads, audited against what its routing declared.

## Diff semantics

The diff-driven detectors judge a change against the tree it lands on:

- **Diff-drift**: a derived surface in the change no longer matches its source.
- **Diff-claim**: a claim the change restates disagrees with the record it restates; a line the same diff removed elsewhere counts as moved, excused once per removed copy.
- **Diff-stale**: the change leaves a surface naming a superseded or retired thing — standing down where the line itself states the allowance for the judged symbol.

The detectors read the diff, not the whole tree: their cost is the change's size, and their verdicts name the file and the expectation. A tree may declare allowances (file|symbol pairs) for survivals it knows are deliberate; an allowance is a decision on record, read by the check, never a silence.
