## `gameright prove deps`: is this machine set up for the tools?

The setup gate (see [setup.md](../setup.md)), in the prove group beside
the static checks. Deps are declared **per toolset** (issue #96):
every distribution that invokes an external program or a non-stdlib
module bundles its own manifest as package data, declaring only the
deps its own commands need — core's manifest is the repo-root
declaration, with a byte-identical copy bundled in the package. Since
issue #2388 a manifest stands as **per-dependency fragments**: one
file per dep, carrying that dep's table alone — `deps/<name>.toml`
at the repo root (gameright-core's set), `data/deps/<name>.toml`
inside each package — and the readers compose a toolset's fragment
set at the point each once read its single file. A new dep lands as
one new fragment file, touching no other dep's file; a dep declared
twice inside one owner's set refuses by name at the composition
(TOML's one-table-per-name rule, carried into the fragment form).
The root fragment set and core's bundled set stand byte-identical
file for file, judged by a test in the core dependency tests. The
command aggregates the manifests of the toolsets actually installed
— discovered through the same `gameright.commands` entry points the
registry federates through — and judges that install: a dep is in
the check's universe only while a declaring toolset is installed,
so a generic-only install never hears about Godot. The tree the
command is run in may carry a declaration of its own — a `deps`
fragment folder or a `deps.toml` at its root, read as it stands
(a tree's own declaration is that tree's surface, not a package
manifest), the surface `setup ci` detects — and that carried
manifest joins the universe too, merged under the same agreement
rules: a tree declares the machine facts no toolset knows (a
program its own workflow shells out to, a shared dep it needs
required rather than optional). The tree is the one `--root` names,
or the one found by walking up from the working directory for the
nearest root carrying a deps declaration; a tree carrying none is
judged on the install alone, exactly as before. A dep several
toolsets declare merges into one entry — the declarations must
agree on how the dep is found, it is required when any declaring
toolset requires it, and the report names every installed command
that needs it. A toolset declares only what its own sources invoke
— gameright-signal, for one, declares the gh CLI its adapters read
through and its capture-review modules, and nothing for its queue
adapter: a runner executing a deployment-configured command is not
an invocation of the toolset's own. A call site added without its
declaration fails the deps call-site guard in the core dependency
tests — add the dep's fragment to the owning toolset's set in the
same change that adds the call site. The aggregate resolves each
dep against this machine — env var, then PATH, then a pinned home
install for programs; the running interpreter for Python; an import
for Python modules — and prints one plain-words line per dep:
found, with version and where, or MISSING with what needs it and
how to get it. A dep that does not apply on the host's platform
(issue #2296) prints as not applicable instead — never MISSING,
never with install instructions for a platform it does not run on.
Missing *optional* deps are reported but pass; a
missing *required* dep is a FAIL (exit 1). No silent skips: if a
dep-backed tool would degrade on this machine, this command says
which dep and why first. And an install whose toolsets declare
nothing at all gets an INFO, never a vacuous PASS over an empty
universe.

Entry fields, one per fragment's table:

- `kind` — `"program"` (found on PATH / via env / via home_glob),
  `"python"` (the interpreter itself), or `"python-module"` (an
  importable module).
- `required` — true: `gameright prove deps` FAILs while it is
  missing (and the declaring toolset is installed). false:
  reported, but the check still passes — only the named commands
  degrade.
- `find` — program only: PATH names tried, in order.
- `env` — program only, optional: an environment variable naming
  the binary, tried before PATH (the tools' own convention, e.g.
  GODOT_BIN).
- `home_glob` — program only, optional: a glob under the user's
  home directory tried after PATH (a pinned local install). It may
  instead stand as a per-platform table (`[dep.home_glob]` with
  one glob per stated platform — `windows`, `linux`, `macos`):
  the running platform's glob is the one tried, and a platform the
  table does not name has no pinned install. Godot's declaration
  carries the table form — its pinned install's name differs per
  platform.
- `platforms` — optional: the stated platforms the dep applies on
  at all (`["linux"]` for xvfb-run, which exists nowhere else).
  A dep that does not apply on the host platform is reported as
  not applicable, never missing. A platform name outside the
  stated set refuses the manifest in plain words.
- `version_args` — program only: arguments that print a version
  line.
- `module` — python-module only: the import name.
- `min_version` — a dotted version floor, where one applies.
- `needed_by` — the commands that need this dep — keep it honest.
- `get` — how to get it, in plain words.

A dep several toolsets need is declared in each of their sets; the
declarations must agree on the structural fields (kind, find, env,
home_glob and its per-platform table, platforms, version_args,
module, min_version) or the aggregate
refuses in plain words, and the merged dep is required when any
declaring toolset requires it.

```
gameright prove deps                    # the tree the working directory is in
gameright prove deps --root <tree>      # a named tree's carried declaration
```
