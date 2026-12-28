# The worktree queue: the design, in the Author's words

Status: current plan
Read when: signal — the worktree queue: the Author's statement of the design, carried whole

## The design, in the Author's words

The Author's statement of the design (2026-12-27),
carried whole:

> I should probably thought drop this worktree queue thing since I don't think you understand the scale of it's role in this signaling system.
>
> What it looks like: a mechanical prepper for all of the file/repo stuff anything working on the signal chain may require. When a job comes in, it preps the repo(s) and protocol docs the worker(s) will require.
>
> Here's an example workflow:
> 1. Worker claims issue(s) and subscribes to NOTIFY on worktree queue.
> 2. Issue claim flags to the queue that the worker needs a worktree with its required configurations. (If it's an agent doing an A, C, D, or G flow, it cuts down the protocols and skills to exactly what it needs to complete its predetermined role.)
> 3. (For this example:) Mechanical worktree queue system looks at the supplied configuration requirements and the available static worktree dirs for the repo(s), then assigns the worktree(s) to the worker updates all of its components to the latest main and configures the Gather protocols.
> 4. Worktree queue sets the 'ready' flag from 0 to 1 on the job's NOTIFY item.
> 5. Gather worker sets the worktree's 'in_use' flag and prepares the session-plan.md and session-context.md files for the main worker.
> 6. When Gather completes, the Gather worker terminates and that termination triggers the 'in_use' flag from 1 to 0, 'ready' flag from 1 to 0, increments the 'job_phase' by one, and starts up a NOTIFY for the main UIP worker to trigger when the 'ready' flag swaps back to 1.
> 7. The mechanical worker queue preps the worktree again. It swaps the Gather protocols for the UIP protocols, organizes any 'Before' media or measurements for proves that the UIP will need for its P step, then sets the 'ready' flag from 0 to 1.
> 8. The UIP worker starts up on that flag change, sets the worktree 'in_use' to 1, then completes its work and advances the 'job_phase' as it progresses from U to I to P. On exit, it sets 'ready' to 0, advances the 'job_phase' and queues up the NOTIFY for the Document worker.
> 9. Blah blah blah mechanical worker, cleanup, flags.
> 10. Document worker does its thing using the session-plan doc to update any state docs or issue cards.
> 11. Document finishes, flags fire, mechanical worktree thing sets worktree slot to available and cleans everything up.
>
> It can also have a flag so that if a main merge happens beneath the job, it can auto-pull main and inform the worker if a conflict has appeared.

