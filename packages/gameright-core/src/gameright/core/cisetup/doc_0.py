from __future__ import annotations


DOC_0 = """``gameright setup ci``: generate the GitHub Actions workflow for a tree's checks.

Every gate GameRight ships is a headless CLI call with an exit code
and a RESULT line — CI-ready by construction. What adopters did not
have was the wiring: docs/adopting.md prescribed copying the pattern
of GameRight's own ``changelog-pr`` workflow by hand. This command
is that wiring, generated: it looks at the tree, finds the check
surfaces the tree actually carries, and writes
``.github/workflows/gameright.yml`` with a job per wired surface.
Each job installs the latest published gameright at run time
(issue #392) and reports the version it resolved before its
check runs — provenance replaces the pin. The harness's own
tree is the exception (issue #902): its jobs install the
checkout's own build and report its version and head, the
home form (:mod:`gameright.core.ciform`).

The surfaces, and how each is detected — each mirrors how the check
itself decides applicability, so a check that would only INFO-skip
on the tree never gets a job:

- **changelog** — the tree carries the changelog scheme:
  ``CHANGELOG.md``, or pending entries under
  ``changelog/unreleased/``. The job is the ``changelog-pr``
  pattern generalized: a shallow checkout plus the base-ref
  fetch, the change set diffed against the PR base,
  ``doc changelog check`` over it.
- **roadmap** — ``design/roadmap.yaml`` exists (``doc roadmap
  check`` checks nothing without a source).
- **code-map** — ``design/code-map.md`` exists (``doc code-map
  check`` degrades to an INFO over a missing map).
- **contracts** — the tree declares doors in
  ``design/routes.yaml`` (``prove contracts`` validates the
  registry those routes route through).
- **load-graph** — the same doors declaration (``prove
  load-graph`` checks the routing graph itself). Wired beside
  contracts since the starter (issue #139) made the routing
  check a CI citizen: the demo's graph checker had no automated
  trigger at all, and its rot was invisible until someone
  remembered to run it (issue #141). The doors section is the
  trigger, not the file (issue #339): routes.yaml is also the
  one place the caps layer reads ``code_roots`` / ``file_types``
  from, and a tree that declares the file for the caps alone
  has not adopted routing — wiring the routing jobs on the
  file's mere presence hands it a load-graph job it cannot
  pass without the full doors adoption it may have declined
  on the record. An empty or misshapen doors section declares
  no doors, the same reading ``prove load-graph`` itself
  gives the section.
- **claims / decisions / gates** — the tree serves the
  shared scenario profile (recorded in ``SETUP_NOTES.md``'s
  scenario block, issue #556) AND declares its coordination
  config in ``design/status.yaml``. The three checks read
  that config — the requester's repo pool, the registers'
  paths — and over a tree without it each fails in plain
  words (no repos configured; a register it cannot read is
  unverified), so the profile alone earns no job: the
  declaration is the trigger, the same rule as every other
  surface. A shared tree that has not yet declared the
  config still carries the three in ``setup proof``'s
  closing set, run by the session; CI wires them when the
  declaration lands.
- **tasks** — ``design/tasks/`` exists (``doc task check``
  lints the task files' format; it fails over a missing folder,
  so the folder's presence is the surface).
- **file-cap** — the tree's effective code roots hold at least
  one file of a configured file type (``prove file-cap`` INFOs
  over an empty universe — issue #64's no-vacuous-PASS rule).
- **script-cap** — the tree carries at least one ``.gd`` file
  (``prove script-cap`` checks nothing on a scriptless tree;
  wiring it there would be a vacuous green). Added with the
  dogfood pass (issue #283): a Godot tree's scripts are as much
  a CI citizen as its Python files. Its check is the godot
  toolset's, though, so in the coupled form the surface earns
  a job only where the coupling declaration consumes that
  toolset (issue #826, below).
- **deps** — the tree carries its own deps declaration at the root
  (a ``deps.toml``, or the ``deps/`` fragment folder).
  Detected and reported, but deliberately given no job (issue
  #361): ``prove deps`` proves a machine is set up for the tools,
  and a stock CI runner never is that machine, so its job would
  be red from its first run without saying anything about the
  tree. The full reasoning stands at ``NO_JOB_SURFACES`` in
  ciworkflow; the report's words are ``DEPS_NOTE`` below.
- **prove** — the tree declares its prove ruleset in
  ``design/prove_rules.yaml`` (issue #283). The job is the
  changelog job's shape — pull-request only, the same
  base-ref fetch — because the umbrella is diff-driven: it selects
  the checks the change set needs from the tree's own ruleset
  and runs them under one verdict. A tree without a ruleset
  gets no prove job: the umbrella's built-in default selection
  is a local convenience, not a CI declaration the tree has
  made. docs-size deliberately gets no job of its own:
  standalone it is the flat INFO sweep, which cannot fail, so
  a job for it would be a vacuous green — its tier judgement
  rides this surface, where the ruleset drives it.
- **affected-tests** — the tree carries at least one
  ``test_*.py`` file (issues #844, #868). The job is the
  prove job's shape — pull-request only, the same base-ref
  fetch — running the selection the change set earns
  (``prove affected-tests --pr --run``): the tests a change
  touches, derived from the tree's own import graph, run
  under one verdict. A testless tree gets no job: the
  selection would select nothing on every change, a
  vacuous green. The published form's job carries a carry
  probe (issue #902): the command stands in the tree ahead
  of the release that carries it, and the job installs the
  latest published build, so until that release publishes
  the probe stands the job down with the reason named on
  its face instead of letting the run die on argument
  parsing; the first run whose installed release carries
  the command runs the selection with no further change.
  The probe is not this job's craft: the generator derives
  one for every published-form job whose command is a
  prove subcommand, from the job's own command — the
  plain jobs' checks carry theirs on the same terms.
  The job also carries the provisioning (issue #907):
  it is the one generated job that runs the tree's own
  suites, so the generator derives provisioning steps
  from the tree's deps aggregate (ciprovision) — the
  declared external programs a stock runner lacks, stood
  up before the selection runs — where every other job
  judges with the gameright install alone.

"""
