bump: patch
ship: yes
kind: changed

- The tests job's failure report names each failure once: the aggregated step's lanes write every failing suite's full FAIL/ERROR blocks to a label-keyed failure-details file (uploaded as the run's tests-failure-details artifact) instead of replaying them into the log, and the per-suite summaries print once, in the collected summary at the job's tail, each closing line naming its detail file.
