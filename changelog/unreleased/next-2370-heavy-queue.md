bump: patch
ship: no
kind: fixed

The heavy-job queue reads a process's start stamp and zombie state on macOS (issue #2370), and runs jobs submitted in the same second in submission order (issue #2378).
