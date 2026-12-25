## Token efficiency — the evidence, as it stands

"Token-efficient" above is a claim this project tests in the
open, negative results included — the full record, per run,
stands in the benchmark rows under `state/benchmarks/results/`,
under the protocol in
[`state/benchmarks/README.md`](https://github.com/ViraXVespa/GameRight/blob/main/state/benchmarks/README.md), which also
states the publication rule: a number is quotable only when its
cell has at least three runs per arm on a current version.
What the evidence supports today, in the audit's qualified
wording:

> In one benchmark — one real third-party Godot RPG, one job,
> three runs per arm, GameRight 0.1.1, CLI surface only — a
> fully configured project used ~16% fewer median tokens than
> no harness on a precisely-specified job (break-even ~12.5
> similar jobs). On a loosely-worded version of the same job,
> and with light configuration under either wording, the
> harness used more tokens.

A second subject (attrs, the generic path) is measured on the
current version line in the same record, and two of the cell
families once listed here as still owed have since landed in
that record: the full-tier trial under the current
full-configuration definition, and the setup-cost replication
(both at 0.1.6). The one cell family still owed is the
MCP-enabled with-arms, tracked on the repo's issue board
(#188); until it lands, the qualified wording above is the
claim.
