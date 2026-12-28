bump: patch
ship: yes
kind: fixed

The protocol's Prove form now states the PR watcher's cadence (issue #2309). The form named the watcher as how the board's verdict is read but bounded no cadence, so a seat's Prove could degrade into re-polling an unchanged head — DD #3015's silent seat re-ran the watcher four times against the same head beside a sleep-poll, the same flag re-presented each time and never disposed of. The Prove passage in `protocol/guip.md` now states the cadence in the watch's own terms: the verdict stands in the layer's record, so the watch is read when the landing machinery moves — a settlement standing on the head, a check-run's completion, the consumer's act — and a seat waiting on a board states its wait by the event it waits on. A head with no settlement reads unsettled: the wait is the verdict, and re-reading an unchanged head for the same answer discharges nothing.
