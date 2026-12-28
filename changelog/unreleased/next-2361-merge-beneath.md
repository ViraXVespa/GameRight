bump: patch
ship: yes
kind: changed

The worktree queue gains the merge-beneath flag (GR #2361, slice 5): a dispatch may declare the flag (`signal emit started --merge-beneath`), and it stands on the taken row beside the pull's record — the origin/main head last pulled beneath the job and a standing conflict's account. A turn of the cycle between the fill and the prep turn pulls origin/main into a flagged job's tree where main has moved beneath it: a clean pull stands as a merge in the tree with the head recorded and the write's NOTIFY fired, so the worker learns of moved ground in the act; a conflicting pull is aborted whole — the tree stands as it stood — with the conflicted paths recorded on the row and named by the list read until the worker's own resolving merge clears them; a pull git refuses for another cause defers, untouched, to the next cycle. An unflagged row is never pulled.
