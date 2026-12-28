bump: patch
ship: yes
kind: fixed

The wheelhouse keeps three generations (issue #2374): the tree install's first board specimen priced a defect in its prune — a package's slot stood only under its current tree hash, so diverging trees (a PR's merge tree, and the main advancing under it between the PR's runs) evicted each other's wheels on every cache save, and a run whose neighbour had merely moved paid a rebuild per moved package (the specimen: gameright-signal rebuilt for ~2s inside an otherwise warm run, its tree changed under the PR by a landing in the signal package — the miss itself correct, the eviction the defect). The install script now keeps the current hash slot and the two newest others per package, pruning the rest; the wheelhouse stands at ~2MB a generation, so three generations are a few MB against the cache's room.
