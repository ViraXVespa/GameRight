## Three rules that apply at every step

1. **Pass `--root` when a script depends on the tree.** A tree
   command's default root is the project tree the working
   directory stands in: the nearest ancestor carrying a project
   marker (a `.git` entry, a `design/` folder, a
   `project.godot` file, or the changelog layout), and outside
   any tree the command
   refuses in plain words rather than guessing. The one
   exception is `gameright setup starter` — the command that
   creates the markers: when no root resolves, it takes the
   working directory itself as its root (an empty directory
   is its clean case) and says so on its face. (The default
   used to be the checkout holding the *installed GameRight
   code* — for a pip install, the venv's `site-packages`, so a
   command run inside a game repo without `--root` searched the
   Python environment's own files; issue #137 fixed the
   default.) Interactive use inside a tree needs no `--root`;
   every example below still runs from the repo's root and
   passes `--root .`, so a copied command works from anywhere
   and a script never depends on where it happens to stand.
2. **Read the `RESULT` line.** Every command ends with one
   machine-readable `RESULT` line; `PASS` exits 0, `INFO` exits
   0 (nothing to check, or nothing found — the lines above it
   say which), `FAIL` exits 1 with the problem named in plain
   words.
3. **Missing state degrades in plain words — with two
   exceptions.** A command whose surface a tree lacks reports
   `INFO` and changes nothing. The exceptions, both `FAIL` by
   design: `gameright doc code-map check` on a tree with no
   code map (a missing map in an existing tree is a finding,
   not an absence), and `gameright media sfx` with no cue spec
   (it is a generator; with no spec there is nothing to
   generate). Both name the missing file.

The work itself, once these surfaces stand, runs on the job
cycle — [job-cycle.md](../job-cycle.md): one gather over the
mapped context, the named outcome, the cheapest proving
check, an honest finish. The steps below install the
surfaces that cycle reads.
