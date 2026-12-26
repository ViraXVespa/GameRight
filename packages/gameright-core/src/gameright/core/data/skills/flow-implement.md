# Implement — the named outcome
Skill: flow-implement
Version: 4
Applies when: a flow run reaches the implement step — the task and the approach (or its recorded absence) are in hand and the diff is owed
Summary: Implement the named outcome, not a guessed cause: inside the approach's scope, mapped assertions updated for behaviour changed, the record kept as facts land.
Routes: local, cloud

Address: this step stands at `job-cycle.implement` — resolve it with `gameright look route --job job-cycle.implement` and read the manual it names only on FAIL or for a flag.

<!-- gameright-setting:flow_understand:on:start -->
1. Implement the named outcome the approach states.
2. Stay inside the approach's declared scope. A file outside it is touched only with the reason recorded in the same turn — scope discovered, never scope drifted.
<!-- gameright-setting:flow_understand:on:end -->
<!-- gameright-setting:flow_understand:off:start -->
1. Implement the named outcome. There is no approach: the task and the packet are the whole brief, and the record says so.
2. Stay inside the brief's declared scope. A file outside it is touched only with the reason recorded in the same turn — scope discovered, never scope drifted.
<!-- gameright-setting:flow_understand:off:end -->
3. New systems need an agreed owner, a design doc, and their entry and save behaviour settled before code. Helpers inside one system are the implementer's call; a new cross-system owner, a live-module replacement or a greenfield rewrite needs approval first.
4. Update mapped assertions for behaviour you change. Add a check or a runner only when existing coverage cannot express the requirement.
5. Keep the record as facts land: changed files, decisions taken inside the approach, results replaced not appended. If blocked or awaiting a design decision, update the task and stop that work — do not route around the block.
6. Produce the diff artefact and stop: proving it is the next step's work, and the job cycle's finish (docs, code map, changelog) closes with the prove step's verdict in hand.
