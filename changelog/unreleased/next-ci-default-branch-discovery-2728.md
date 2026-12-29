bump: patch
ship: yes
kind: fixed

The CI generator's default-branch discovery no longer reads the name from the checkout's own branch (issue #2728). The discovery stands on the remote's own record — the origin/HEAD pointer, then a standing origin/main ref — and on the standing name `main` where neither stands to read. A checkout standing on a working branch, which is every CI checkout of a pull request or a dispatched branch (the board fetches the head ref alone, so no remote record stands), had its working branch written into the generated workflow's push trigger, and the drift read (`gameright setup ci --check`, and the specimen that runs it) failed on a workflow file that stood correct — the failure that held PR #2707's tests context red. The standing workflow files are unchanged: they already name the true default.
