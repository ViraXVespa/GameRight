bump: minor
ship: gameright-core
kind: changed

## The coupled consumption's no-install form (GR #2924)

A coupled consumer no longer installs anything. The registry
discovers a coupled source tree from core's own place in it
(new `registry/pathfind`): its providers load by path behind
the installed ones, a distribution standing in both forms
registering once from its install; the MCP declaration and
dependency-manifest walks ride the same discovery. The
coupling tool gains a `path` verb printing the partner's
derived source set as one line a shim puts on its import
path, and loses the venv form whole — setup builds no venv,
installs nothing, and writes no marker; advance is
fast-forward only, with no refresh standing behind it; the
generated coupled CI couples by path through $GITHUB_ENV
and reports the partner tree's own declared version beside
its HEAD. `setup install-check` gains the coupled face:
where no distribution is installed and a coupled tree
stands, the path form is the check's subject, its lines
naming the form, the tree, and its HEAD.
