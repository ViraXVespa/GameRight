DOC = """``gameright setup starter``: lay down the design/protocol starter.

The design-documentation system (docs/doc.md) was, until this
command, prose prescription plus à-la-carte surfaces an adopter
authored by hand — issue #139's gap 1: "no lay-down starter
exists." This command is the lay-down. It writes the minimal
core the #139 proposal specifies (approved by Vira, 2026-12-09)
into a target tree:

- the slim root ``AGENTS.md`` router section (merged into an
  existing root file between markers, never blindly replaced);
- the two indexes, in the shapes docs/doc.md prescribes —
  ``design/README.md`` (human topic index, explicitly not a
  boot file) and ``protocol/README.md``;
- the first design docs: overview, constraints, one topic door;
- ``design/routes.yaml``, the routing skeleton, preserving the
  demo's role taxonomy (boot / requires / indexes / doors /
  gates / recipes / worker jobs / skills / human / exemptions /
  conflicts / boot maxima / fetch bans) in the block style the
  routes subset parser reads — and written in the carried form
  (issue #1232): every door states its jobs, filled where its
  doc divides into parts and stated empty with its reason
  where it does not, and the standing jobs stand in the
  skeleton's worker jobs section when their charter is laid
  down with the run;
- the code map, the tunables facade, the refs and benchmarks
  conventions, and the core protocol docs (working law, work
  cycle, handoff, prove, tools, doc library, release);
- the Refactorer constitution, ``protocol/refactorer.md`` —
  the operating layer the demo's BOT.md chartered and the
  harness audit found missing (issue #274): the chartered
  cutter role (builders never measure), its job table stated
  as goal statements with the serving tools named — in prose
  and as a machine-readable data block in the routes /
  prove-rules subset shape, for the job loop that routes by
  it — and the per-job report format. Since the agent-routes
  programme (issue #557, slice S2) the constitution is the
  Cloud route's maintenance charter: it is laid down only
  when the tree declares the cloud route — a tree that does
  not declare Cloud receives no Refactorer fixture;
- the agent routes and profiles the run is given
  (``--route`` / ``--agent``, issue #557 slice S2): one
  ``protocol/route-<route>.md`` per declared route, rendered
  from the route model (routegen.py) in generic capability
  language; per profile, its incorporation files (a frame at
  each declared path) and its human-side setup doc,
  ``protocol/agent-<name>-setup.md`` — or, for a profile
  declaring ``operator: human`` (issue #950), its operator
  doc ``protocol/operator-<name>.md`` in operator voice;
  the routes and profiles are recorded under the boot
  section of ``design/routes.yaml``, the one declaration
  home the readers (routedecl.py) validate;
- the usage scenario the run is given (``--scenario``,
  issue #556): one of the profiles docs/setup.md states
  (``shared`` — several people and agents work in the repo
  at once; ``solo`` — one operator). The profile is a plan
  input like the routes: the shared profile lays its
  coordination modules (``sessions``, ``worker``,
  ``automation``) by default, the solo profile pre-fills
  the coordination layer's deliberate skips, and the
  profile is recorded in ``SETUP_NOTES.md`` as data — a
  machine-kept block between the ``gameright-scenario``
  markers (scenarioprofile.py) that ``setup proof``'s
  closing set and ``setup ci``'s check set read back. A
  recorded profile supplies the run's defaults until a
  run names another; naming another is the profile
  change — the module set changes with it, so the change
  takes the deliberate path every set change takes (the
  differing files refused over, ``--force`` replacing
  them), the block is rewritten in the run that lands
  it, and the change re-opens exactly the setup steps
  the new profile's set adds or drops. A run that names
  no scenario on a tree that records none lays down
  exactly the plain shape — the profile is never assumed;
- the engine the run names (``--engine``, issue #949):
  one of the stated engines (``godot``, ``other``,
  ``none``), recorded in ``SETUP_NOTES.md`` as data — a
  machine-kept block between the ``gameright-engine``
  markers (enginefact.py), beside the scenario block, in
  the platform fact's form (platformfact.py, issue #946).
  The fact carries no module set and opens no steps: it
  is the tree's declaration of which engine it serves,
  read by the surfaces whose behaviour differs by engine
  so they can say which engine they took — the recorded
  fact when one stands, the tree-content detection (a
  ``project.godot`` at the root) when none does. A run
  that names no engine records none and assumes none;
- ``design/prove_rules.yaml``, the prove umbrella's
  selection declared as the tree's own data (issue #277),
  with the default selection written out in full, so the
  selection a tree runs is the selection it can read;
- the changelog scheme's directory, ``changelog/unreleased/``,
  its local record ``changelog/README.md``, and the setup's
  own record, ``SETUP_NOTES.md`` — the two create-once files,
  governed by the fourth discipline below.

Plus the opt-in modules of #139's menu, each individually
selectable with ``--module``: nothing unselected is written,
routed, or indexed.

Five disciplines govern the whole run:

- **Generated files come from their owning commands, never
  from static starter text.** The roadmap is created by
  ``gameright doc roadmap init`` and rendered by its
  ``render``; the task surface by ``gameright doc task new``
  (which is also what creates ``design/tasks/`` and its
  generated index); the CI wiring by ``gameright setup ci``
  (called directly — same package). The dispatches go through
  the CLI itself, the path a user takes, exactly as
  ``setup ci``'s auto-render runner dispatches its renders.
  Because the starter orchestrates the doc toolset's
  generators, it refuses in plain words, before writing
  anything, when that toolset is not installed.
- **No silent overwrite.** Every authored file is compared
  before anything is written: a file that already exists with
  different content is a plain-words refusal naming all of
  them (``--force`` overwrites deliberately). ``AGENTS.md``
  is the one merge: the starter owns a marked section inside
  it and appends or (with ``--force``) replaces only that
  section. The root ``README.md`` is likewise only ever
  merged — the roadmap markers are added when absent, its
  prose is never the starter's to rewrite.
- **Two files are create-once, never managed** (issue #234).
  ``changelog/README.md`` (the changelog scheme's local
  record: the entry scheme and the version anchor) and
  ``SETUP_NOTES.md`` (the setup's record of itself) both
  exist to be edited by the adopter after lay-down — the
  notes record the actual setup; the anchor moves at the
  project's own releases. So they stand outside the
  comparison above entirely: written only when absent,
  reported by name when present, and never compared,
  overwritten or refused over on any re-run — ``--force``
  does not reach them either. The starter's ownership of
  them ends at their creation; its closing accounting checks
  their presence, never their content.
- **An existing design corpus is classified before anything
  is proposed.** A tree whose ``design/`` or ``protocol/``
  already holds docs the starter did not write is not a
  lay-down candidate: the run refuses and points at
  ``--classify``, which prints the classification worksheet
  (current path, routes role, header status, functional
  class, proposed destination) and writes nothing. That is
  #139's migration rule: worksheet first, moves later, by
  hand, with the worksheet in view.
- **The starter creates its own root** (issue #567). Root
  resolution demands a project marker, and this command is
  the one that creates the markers: run bare in an empty
  directory — the documented clean case — no root resolves
  from the working directory's ancestors, so the working
  directory itself is the root and the run says so on its
  face. Every other command keeps the plain no-root
  refusal; the fallback is this handler's alone, it is the
  caller's own directory (never an invented parent — the
  #137 lesson stands), and it changes only where the
  lay-down anchors, never what it writes.

The run finishes by proving its own work: the prescribed
checks (``prove load-graph``, ``doc code-map check``,
``doc task check``, ``doc roadmap check``, ``setup ci
--check``) run over the laid-down tree and their verdicts are
reported; a starter whose output fails its own checkers has
failed, whatever it wrote. The CI wiring is generated by
``setup ci`` and includes the load-graph and task jobs
(the surfaces cisetup grew for this), so the routing check
runs in CI from day one — the demo's checker had no automated
trigger, and its enforcement was prose (issue #141).

Status vocabulary, per docs/doc.md and issue #141's lesson:
kind and lifecycle are separate axes, each a closed set
declared in the folder indexes — kinds in the doc headers
(``current plan`` / ``index`` / ``record`` for design,
``protocol`` by folder for protocol), lifecycle
(``settled`` / ``in build`` / ``open``) in the indexes'
tables and the protocol docs' Status lines. Templates carry
prompts, never invented project content: placeholders name
the decisions the owner still has to make.
"""
