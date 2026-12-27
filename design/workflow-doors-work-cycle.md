# The work cycle doors

Status: current plan  
Read when: the design of the doors that carry a piece of work — slice, filing, job-cycle, flow

Four doors carry a piece of work from its filing to its landing. Each is a protocol or a declaration, not a toolset: their code stands in core where machinery is needed, and their design is the shape of the work itself.

## Slice

The slice door (`protocol/slice.md`) is the worker protocol: a slice is one door.job batch of work, carried by one seat in one worktree. Its design: the session-plan card is the work's kept record; the packet is assembled from the routing table (the door's manual section, the code-map rows, the governing design) rather than pasted from a brief; `slice expand` materialises the packet, `slice adjust` keeps the index current as the work teaches, and `slice commit` lands one job per commit, checking for a fresh passing gate and never pushing. The batch is the PR; commits carry the jobs.

## Filing

The filing door (`protocol/filing.md`) is the board's filing form: families, waits, grouping, and the Acceptance head. Its design: an issue is a self-contained record — complete context in one record, never a citation to a deletable local path; waits are native blocked-by relations or stated absences, never prose; severity ("how bad is this?") and priority ("how badly does this need to be fixed?") are weighed separately, and neither is a triage ordering. The filing form is what makes the board the task interface: a card a cold reader cannot act on is a filing defect.

## Job-cycle

The job-cycle door (`docs/job-cycle.md`) states the cycle every piece of work runs: Gather, Understand, Implement, Prove — and Finish as the landing act after Prove. Its design: Understand is its own step, never skipped and never folded into Gather (Gather is structured collection, not judgement); an Understanding is stated in checkable form and proved against the material before Implement builds on it; planned context breaks stand at safe boundaries with the plan current. The operative rules live in `protocol/worker.md` and `protocol/slice-cycle.md` as single sources; the door's page is the human overview and names itself as such — an overview that became a second rule book would be the divergence this design refuses.

## Flow

The flow door (`docs/flow.md`) makes the cycle itself data: a tree declares its steps in `design/flow.yaml`, and the declaration can be checked for coherence before anything runs, toggled per step, and varied per experiment. Its design: the declaration names steps, stops, owners, and the step language; the check judges the declaration's coherence (a stop with no routing, a step with no owner); the runners execute the declared steps — the gather under its arms, then Understand and Implement standing on its record, and the Prove binding closing the pipeline; a corrective edit is one re-entry, bounded. Flow is where the cycle stops being a convention and becomes a surface the machinery can read — the same move the routing table makes for doors.
