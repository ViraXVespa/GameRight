## Affected-test selection: the declaration, the scope, and the derivation

- **The declaration** is the tree's `design/affected.yaml`, in
  the routes subset shape: `test_roots`, `full_triggers` (paths
  whose change selects the whole suite), `always_run` (tests
  whose verdict depends on the tree as a whole), `no_tests`
  (words and generated surfaces), `e2e` patterns, `guards`
  (each guard's name mapped to the inputs that can stale it),
  and the door keying (issue #1563): `suites` (a test root's
  stated door/job addresses), `paths` (path patterns keyed to
  addresses) and `always_suites` (suites the PR selection
  unions whole) — and the reader keying (issue #2092):
  `readers` (a path or pattern mapped to the test modules
  that read it). No declaration: the test roots are discovered
  on disk and the standing defaults stand. A declaration that
  cannot be read is refused in plain words, never silently
  defaulted past, and a keying address the routes map does
  not carry is refused the same way.
- **The scope** is the tree's own tests: discovery does not
  claim a `tests` directory inside a nested tree — a subtree
  carrying its own project marks (its own `pyproject.toml` or
  its own `design/` directory) that is not one of the tree's
  packages or the tree root itself. A staged copy of another
  project (a benchmark subject's `tree/`) has its own suite,
  run in its own context; the selection names every nested
  tree it passed over, so the scope stands on its face
  (issue #914).
- **The derivation** is the tree's own import graph: a changed
  module selects the tests that reach it through the graph,
  transitively, and every selected test is named with its
  derivation — the changed file and the import chain reaching
  it — so the selection can be judged, not trusted.
- **The door keying** (issue #1563) answers where the graph
  is silent — with one declared exception: the declaration's
  own `paths:` entries also stand beside the graph (issue
  #2189). A declared entry is the tree's statement about a
  change class, not a fallback for silence, so a file the
  graph reached still selects the suites its declared
  entries key, beside its own reach. The standing case is
  the composed registry: its defining surfaces (a package's
  definitions family, its commands modules) are reached by
  their own package's tests and judged whole by suites no
  import edge reaches — core's classification pair, prove's
  parity pair — and the graph speaking for the owning suite
  must not silence the declaration there. The standing joins
  (by package, by suite, by door doc) stay behind the graph
  exactly as before. Suites are keyed by door/job from the routes
  map: a suite's key is the door(s) `design/routes.yaml`
  joins to its system (its package), derived from the map,
  or the declaration's stated `suites:` addresses where the
  tree states them — each address checked against the map at
  the read, a `door.job` the map does not carry refused. A
  changed file no test imports keys to its doors — by the
  declaration's `paths:` patterns, by its package, by its
  suite — and selects those doors' suites whole: a baseline,
  a rules file or an unimported module earns its door's
  suite instead of the corpus. The root suite keys to no
  door: the map declares it doorless, a verdict on the whole
  tree, and a tree carries it as an `always_suites` entry
  when it wants that verdict on every PR. A file standing
  in a doorless suite keys to that suite itself (issue
  #2007): the root suite's own files — a test the change
  removes, a fixture the suite reads — earn the root suite,
  not the corpus.
- **The reader keying** (issue #2092): a data file's reader
  tests can stand where neither derivation above can name
  them — the graph reaches a data file only through its
  nearest enclosing package (whose tests may not be its
  readers, or which may not exist), and the door keying
  names doors, not tests, so a data file in a doorless
  suite keys only to the suite itself. The declaration's
  `readers:` entries close that class: a path or pattern
  mapped to the test modules that read it, in the
  `always_run` naming form. A change to a keyed file
  selects exactly its named readers, and the entry answers
  its file whole — the file does not also widen through
  its home suite. Every named reader is judged against the
  tree at the declaration's read: a name resolving to no
  standing test file refuses the declaration in plain
  words. With the form standing, a tree whose local
  derivation is hand mappings over the same classes (a
  data file's readers, a sys.path-imported tool module's
  tests — the graph never sees either edge) can delegate
  its module selection wholesale, entry by entry.
- **The removal leg** (issue #2123): a changed path that
  does not stand in the tree is a removal (or a rename
  away), and a deletion's blast radius is its readers —
  who stand on paths the change never touches, so no
  derivation above can see them. The consumer graph
  (`affected/readers`) derives the tests that reach the
  removed surface through the tree's path references (a
  read position: a `read_text` receiver, a read-mode
  `open`, a module loader's argument) and its imports,
  each test named with its chain, and they join the
  selection before the no-tests classes are consulted: a
  removed surface's class is no answer to its readers. A
  removed path no standing file reads derives nothing and
  keeps its standing treatment. Readers standing in
  non-Python text are not derived, and a path merely
  named as data (a declaration's tuple, a surface list)
  is not a read — the boundary stands stated in the
  module.
- **The safe default:** a full trigger, an unmapped path, or
  a code change no test imports and no key of any kind
  reaches selects the whole suite; a new module with no
  test must not pass by running nothing. Words-only changes
  select nothing of their own.
