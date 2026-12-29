## Which agents: routes

Scenario selects the machinery; routes select the
agent-facing files, declared in `design/routes.yaml`.
The starter takes them as plan inputs
(`--route local --agent grok-build`) and renders the
agent-facing files — route protocols, per-profile files,
each profile's placed skills in its agent's native skill
location (issue #947), the Cloud route's Maintenance
charter — and `setup starter --check` audits them against
the declaration. [routes.md](../routes.md) gives the full
account.

A tree whose operator is a person, not an agent, declares
it on a profile — `operator: human` in the same
declaration — and the generated surfaces render in
operator voice instead: an operator doc in place of the
agent setup doc, and the router naming the human.
`gameright doc skills --operator human` prints the bundled
skills in the same voice. The declaration is the only
input; nothing is configured anywhere else.
