## Context breaks (authoritative rule)

- **A planned compact stop is mandatory.** Stop and wait. Do not continue into the next phase, and do not keep working until an automatic compact fires. {{owner}} compacts, or explicitly says continue.
- **Safe stop points.** Finish the operation already in progress — never interrupt a mutation, test, or tool call. A compact is safe before Verify/Prove, and before a follow-up Gather or Implement. Never stop in the middle of the first Gather or the Implement that follows it.
- **Plan current before stop.** Write the kept sections and index updates when facts land, not for the first time at the stop. Discard raw exploratory output. Tell {{owner}} the plan is current and that you are waiting. Resume in the same session.
- **Post-compact resume.** Run one `gameright slice expand --all` from the current `session-plan.md` index, then continue. Do not re-run `slice start`, do not re-walk the tree, and do not repeat lookups the packet holds.
