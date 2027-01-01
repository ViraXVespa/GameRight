bump: patch
ship: yes
kind: fixed

The live suite's first run (GR #3028) died on its first leg: a truncated /state read raised out of the surface leg and killed the run whole — no account, no cleanup, no repro filed, the exact silent-stop class GR #3031 names. Two cures, both in the suite's own machinery. A leg that raises is now a failed leg on its evidence: the runner captures the exception into the leg's account, the run continues through its remaining legs and its cleanup, files the leg's repro, and still fires its own finished emission. And the suite's /state read retries twice on a truncated body before failing the leg on the evidence — the route's intermittent mid-body close (filed as GR #3112, the layer's hole) no longer ends a run on first contact, while a body that never arrives whole still fails honestly with the byte counts standing. Two specimens cover the cures in the suite's unit tests.
