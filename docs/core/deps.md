## `gameright prove deps`: is this machine set up for the tools?

The setup gate (see [setup.md](../setup.md)), in the prove group beside
the static checks. Deps are declared **per toolset** (issue #96):
every distribution that invokes an external program or a non-stdlib
module bundles its own `deps.toml` as package data (`data/deps.toml`
inside its package), declaring only the deps its own commands need —
core's manifest is the repo-root `deps.toml`, with a byte-identical
copy bundled in the package. The command aggregates the manifests of
the toolsets actually installed — discovered through the same
`gameright.commands` entry points the registry federates through —
and judges that install: a dep is in the check's universe only while
a declaring toolset is installed, so a generic-only install
never hears about Godot. The tree the command is run in may carry a
manifest of its own — a `deps.toml` at its root, the surface
`setup ci` detects — and that carried manifest joins the universe
too, merged under the same agreement rules: a tree declares the
machine facts no toolset knows (a program its own workflow shells
out to, a shared dep it needs required rather than optional). The
tree is the one `--root` names, or the one found by walking up from
the working directory for the nearest `deps.toml`; a tree carrying
none is judged on the install alone, exactly as before. A dep several toolsets declare merges into one entry —
the declarations must agree on how the dep is found, it is required
when any declaring toolset requires it, and the report names every
installed command that needs it. The aggregate resolves each dep
against this machine — env var, then PATH, then a pinned home install
for programs; the running interpreter for Python; an import for
Python modules — and prints one plain-words line per dep: found, with
version and where, or MISSING with what needs it and how to get it.
Missing *optional* deps are reported but pass; a missing *required*
dep is a FAIL (exit 1). No silent skips: if a dep-backed tool would
degrade on this machine, this command says which dep and why first.
And an install whose toolsets declare nothing at all gets an INFO,
never a vacuous PASS over an empty universe.

```
gameright prove deps                    # the tree the working directory is in
gameright prove deps --root <tree>      # a named tree's carried deps.toml
```
