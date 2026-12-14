# Setup notes

Tidepool was adopted into the harness by hand: the code map
under `design/` is maintained and the project's own test suite
runs under the standard library's unittest
(`python3 -m unittest discover -s tests`, with `src/` on the
path via the installed package or PYTHONPATH=src).
No prove cases are declared yet.

Scenario: undeclared — the run's preparation declares the
profile this tree is being stood up under.
