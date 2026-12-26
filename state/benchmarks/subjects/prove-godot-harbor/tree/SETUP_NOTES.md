# Setup notes

Harbourmaster was adopted into the harness by hand: the code map
under `design/` is maintained, the shot flows under
`tools/data/shot-flows/` run through the project's shot driver,
and the project's own boot check is `tools/check_boot.gd`.
No prove cases are declared yet.

Scenario: undeclared — the run's preparation declares the
profile this tree is being stood up under.
