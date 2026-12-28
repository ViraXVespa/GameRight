## Full setup for a non-Godot project: what is not applicable, and when it is done

**Not applicable to a non-Godot project** — named, so no
reader counts them as unmet:

- **The `scripts/` move** — replaced by the `code_roots`
  declaration above.
- **`prove script-cap`** — the Godot toolset's cap over
  GDScript; `prove file-cap` is its generic counterpart.
- **The shot protocol** — `shot capture` / `shot flow` /
  `shot gaps`, the `tools/data/` shot set (flow files,
  `states.json`, movies, tutorial shots, the text-size
  contract), and the game-side shot driver. There is no
  engine to pose. A package project's runtime evidence is
  its own test suite, which `prove selftests` runs (the
  `tests/` suite plus any standalone `--selftest` scripts).
- **The runtime gates and the godot-qa checkers**
  (`prove gd-load`, `prove dupes`, `prove unused`) — they
  load and run a Godot project; there is none.
- **The ship group's Godot targets** (the web/Pages export
  and the itch target) — they export Godot builds. A package
  releases through its own packaging, with the changelog
  discipline above as its release record.

**Full setup is done when these results hold** — the
tier's completion checks for a non-Godot project, stated
so the set cannot pass over an empty tree:

- `gameright doc code-map check --root .` PASSes
  non-vacuously: its live-file universe — the `.py` files
  under the declared `code_roots` — contains the project's
  modules (the check's line reports the count; the map's
  rows name paths under those roots), and the diff is
  exact: UNMAPPED, MISSING, and DUPLICATE all zero.
- `gameright prove load-graph --root .` PASSes over the
  whole routed doc set.
- `gameright prove file-cap --root .` PASSes with the
  tree's declared types: no file over its type's cap, and
  no duplicate basename in the scope its type declares.
- `gameright look func <a function name> --root .` finds
  its definition in the declared roots with **default
  paths** — no `--path` override pointing the tool at
  where the code lives. Its sibling `look xref <the same
  name> --root .` finds its hit on the same terms: xref's
  default search paths lead with the declared `code_roots`
  (the content folders `design/` and `data/` stay in the
  set — the declaration governs where the code lives, not
  where the docs live), so the step-2 xref check holds on
  a package tree exactly as it does on a Godot tree.
- The standing surfaces report green together:
  `gameright doc roadmap check --root .` PASSes,
  `gameright doc task check --root .` PASSes,
  `gameright setup ci --check --root .` PASSes against the
  tree and the generating GameRight, and
  `gameright doc changelog next --root .` reads the
  tree's base version and its suggestion — the changelog discipline is live,
  not just filed.

**Payoff:** the full savings, on the layout the project
ships by — context, proof, docs, and evidence all reading
one declared shape, with the checks holding it that way.
**Cost:** the docs restructure and the declarations, done
once, on purpose. No code moves.
