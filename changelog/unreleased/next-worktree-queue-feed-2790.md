bump: minor
ship: yes
kind: fixed

The worktree queue's draw is fed on the desks' standing dispatch form (issue #2790). A `signal emit started` naming no `--course` now derives the course from its worker id where the id carries the course form — the remainder after the desk prefix, opening with the card's number — and takes the course's tree in the act, as an emission naming its course does; an explicit course wins, and a read-only worker derives nothing. The queue binding also records the holding worker's name on the row on every take path (the dispatch binding and the assignment draw), and the pool cycle's reap reads the finish from that named worker where no Job link stands — a take whose holder stands finished is released and reset as a Job-finished take is, instead of standing taken forever, and a take whose holder stands open is never reaped on the other read.
