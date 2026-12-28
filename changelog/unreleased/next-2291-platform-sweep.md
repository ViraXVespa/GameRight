bump: minor
ship: yes
kind: added

`gameright prove platform` runs a tree's platform sweep (issue #2291): the cases `design/platform_cases.yaml` declares for the running platform, on demand and outside the per-change prove path. A test module listed under a case's `tests:` leaves the suite runners and runs only in the sweep. A failing case whose known issue is open reports KNOWN, and must pass once that issue is closed. GameRight's own declaration moves 92 test modules from the setup, media, Godot, watch, retirement, heavy-queue and encoding families into the sweep.
