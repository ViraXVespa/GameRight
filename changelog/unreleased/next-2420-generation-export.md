bump: patch
ship: yes
kind: fixed

The conditional state read's missing wire (issue #2420, slices 1–2): `domainread.read_generation` stood defined in the read layer's reads module but was never carried into the package's export list, so the domain serve's `state_generation` — the one route the conditional read stands on — refused every conditional request by name ("has no attribute 'read_generation'") while unconditional reads, which never touch that route, answered whole. The board's specimens could not see it: the handler specimens' stub domain implements the serve's surface directly, so the wiring between the serve and the read layer's package surface stood unexercised. The export now stands in the list, and a route specimen reads the generation through the real serve class and the package surface both ways — a standing generation, and none before any composition.
