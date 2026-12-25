# The coupling — setup and status

How to set up and read this repo's coupling with DepthDriver. What the coupling is, and this repo's face of it, is recorded in [design/coupling.md](../design/coupling.md).

Per-clone setup is one command — `python3 tools/coupling.py
setup` — and `python3 tools/coupling.py status` reads the
coupling's state. The package list a consuming setup
installs is derived from the partner tree's own
declaration, never carried by the consumer (issue #1004):
on this repo's face that derivation is what a consumer's
setup reads when it installs this tree. The pattern's guards, the CI form, and the
instantiation roster live in the pattern's home and are not
restated here.

## Environment note

On hosts whose git is wrapped (the hub VM's agent shells force
`core.hooksPath=/dev/null` for plain invocations and quarantine
repo-local config keys), the hooks fire through the caller's
lever — `git -c core.hooksPath=.githooks pull` — and partner
resolution rides the declared sibling default. The pattern's
home states this in full; on an ordinary clone the one-time
config suffices as written.
