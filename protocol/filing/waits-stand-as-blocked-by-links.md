## Waits stand as blocked-by links

A wait stands as a **native blocked-by link** to the issue
waited on — the platform's dependency relation, readable as
data. The `blocked` label may stand beside the link; it
never stands instead of it. A wait on a non-issue bar (a
verdict owed, a design decision, an external condition) is
named on the face in the board's own bar forms and carries
the board's wait label for its kind (`blocked`,
`needs-design-decision`, `awaiting-verdict`,
`waiting-external`).

Dependencies attach only at issue grain: a blocked task
item cannot say so in data, so a step that gains a wait is
promoted in the act (above). When the last blocker closes,
the wait has discharged; the reconciler removes the spent
`blocked` label itself in the certain case, and the desk
cures the rest on the flags below.
