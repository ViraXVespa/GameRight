"""affected — affected-test selection for adopter CI.

The coupled form of the placeholder every coupled tree
carries as ``tools/affected_tests.py`` (DepthDriver's is its
CI spine): one tree's answers hard-coded, copied and drifted
by every adopter. This command derives the answers from the
tree's own structure and declaration instead:

- **The declaration** is ``design/affected.yaml``, in the
  routes subset shape: ``test_roots``, ``full_triggers``
  (paths whose change selects the whole suite), ``always_run``
  (tree-wide tests, unioned into the PR selection),
  ``no_tests`` (words and generated surfaces), ``e2e``
  patterns, ``guards`` (each guard's inputs), and the door
  keying (issue #1563): ``suites`` (a test root's stated
  door/job addresses), ``paths`` (path patterns keyed to
  door/job addresses) and ``always_suites`` (suites unioned
  into the PR selection whole). No
  declaration: test roots are discovered on disk and the
  standing defaults stand. A declaration that cannot be read
  is refused in plain words, never silently defaulted past,
  and a keying address the routes map does not carry is
  refused the same way — the keying is judged against the
  map, never asserted past it.
- **The scope** is this tree's own tests. Discovery does not
  claim a ``tests`` directory that stands inside a nested
  tree — a subtree carrying its own project marks (its own
  ``pyproject.toml`` or its own ``design/`` directory) that
  is not one of this tree's packages (under ``packages/``)
  or the tree root itself. A staged copy of another project
  (a benchmark subject's ``tree/``) has its own suite, run
  in its own context by whoever staged it; run here as unit
  tests, its verdicts are not this tree's — one subject's
  test fails by design (issue #914). A tree that wants a
  different scope declares its ``test_roots``: the
  declaration governs, discovery is only its fallback. The
  selection names every nested tree it passed over, so the
  scope stands on the selection's face.
- **The derivation** is the tree's own import graph
  (``affectedmap``): a changed module selects the tests that
  reach it, each named with its derivation. Where the graph
  is silent — a file no test imports — the door keying
  (``affecteddoors``, issue #1563) answers with the suites
  of the doors the file keys to, so a baseline, a rules
  file or an unimported module earns its door's suite
  instead of the corpus. A file standing in a doorless
  suite — the root suite the map declares a verdict on
  the whole tree — keys to that suite itself (issue
  #2007): its own files are its own suite's to judge.
- **The removal leg** (issue #2123): a changed path that
  does not stand in the tree is a removal, and a deletion's
  blast radius is its readers — who stand on paths the
  change never touches. The consumer graph (``readers``)
  derives the tests that reach the removed surface through
  the tree's path references and imports, each named with
  its chain, before the no-tests classes are consulted: a
  removed surface's class is no answer to its readers. A
  removed path no standing file consumes derives nothing
  and keeps its standing treatment.
- **The safe default** is the placeholder's: a full trigger,
  an unmapped path, or a code change no test imports and no
  door keys selects the whole suite. Words-only changes
  select nothing.
- **The CI surface** is generated, not copied: ``--emit-ci``
  (``affectedrun``) writes the workflow an adopter's CI runs.

Modes mirror the placeholder's: ``--pr`` unions always-run;
``--all`` the whole suite; ``--run`` runs the selection;
``--guard``/``--guards`` the guard gates; ``--e2e-needed``
the e2e gate; ``--files`` names the change set explicitly.
"""
from __future__ import annotations
from .declaration import (
    all_test_files,  # noqa: F401
    load_declaration,  # noqa: F401
)
from .discover import (
    AFFECTED_FILE,  # noqa: F401
    DEFAULT_FULL_TRIGGERS,  # noqa: F401
    DEFAULT_NO_TESTS,  # noqa: F401
    Declaration,  # noqa: F401
    Selection,  # noqa: F401
)
from .readers import removed_surface_tests  # noqa: F401
from .select import (
    e2e_needed,  # noqa: F401
    guard_needed,  # noqa: F401
    needed_guards,  # noqa: F401
    select_affected,  # noqa: F401
)
