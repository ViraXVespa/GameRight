# The prove pack under the prove-modified configuration
Pack: prove
Version: 3
Summary: The prove pack under a configuration that makes every fork's name a standing record on the code map and stands the docs sweep's own report down — the fixture configuration of the prove pack programme (issue #663): the same four members, two of them modified at load.
Members: add-prove-case, stand-up-prove-coverage, sweep-docs-budget, resolve-dupes

Member: resolve-dupes
Replace: 3
Run the fork test before touching anything. If the two sides serve different callers, or differ in literals and semantics those callers depend on — a near cluster is a shape shared, not a behaviour shared — or the pair stands in the tree's do-not-merge list (`tools/data/do_not_merge.json`, each entry carrying its why), it is a fork, not a dupe. A fork is left standing and named: in your report, in `tools/data/dupes_allow.json` where the gate demands it as a confession, and — under this configuration, in every case — on the code map, as a note on the row of the system the fork's files belong to, so the next reader meets the fork where the map routes them. Only a User override of a specific do-not-merge row opens a merge across a listed pair; never merge a fork on your own judgement.

Member: sweep-docs-budget
Disable: 6
