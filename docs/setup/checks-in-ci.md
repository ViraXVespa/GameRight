## The checks in CI

Every check is a headless command with an exit code, so CI wiring
is one generated file on GitHub Actions:

```
gameright setup ci
```

It detects the check surfaces the tree carries and writes
`.github/workflows/gameright.yml` with one job per wired surface
(see [core.md](../core.md)). The workflow goes stale as the
project grows: add
the first `project.godot` or the first scripts and
`gameright setup ci --check` reports the workflow
out of date — regenerate it with `gameright setup ci
--force`. That staleness is the expected consequence of the
tree growing, not a defect in the lay-down. Which of its
three causes applies — the generating version moved, the
check surfaces moved, or the file was edited by hand — is
readable from the workflow's stamped header and job set
against the check's RESULT line; [game-setup.md](../game-setup.md)'s
route (step 7) states the reading. Other CI systems get no generator — the
workflow is a thin shell over these raw commands, run from the
repo root on each pull request, and any CI can run them as-is
(install the latest `gameright` first — `pip install --upgrade gameright`;
a project that has chosen to pin pins its CI the same way):

```
# the changelog entry check — the one job with plumbing: it needs
# the change set diffed against the PR's base ref
git diff --name-status "origin/<base>...HEAD" > change.diff
gameright doc changelog check --root . --diff change.diff --base-ref "origin/<base>"

gameright doc roadmap check --root .    # when design/roadmap.yaml exists
gameright doc code-map check --root .   # when design/code-map.md exists
gameright prove contracts               # when design/routes.yaml declares doors
gameright prove load-graph --root .     # when design/routes.yaml declares doors
gameright setup starter --check --root .  # when design/routes.yaml declares routes
gameright doc task check --root .       # when design/tasks/ exists
gameright prove file-cap --root .       # when the code roots hold code
gameright prove script-cap --root .     # when the tree carries .gd files

# the diff-driven umbrella — the changelog job's shape: pull
# requests only, the base ref fetched and deepened to the
# diff's merge base, the range against the base
gameright prove prove --root . --range "origin/<base>...HEAD"
                                        # when design/prove_rules.yaml exists
```

`gameright prove deps` is deliberately not among them, on any CI
system: it proves a machine is set up for the tools — the
external programs the dependency manifests declare, actually
installed — and a stock CI runner is never that machine, so
wiring it would ship a job that is red from its first run
without saying anything about the tree (issue #361). The
generated workflow carries a comment saying so where the job
would have stood. Run the check on a set-up machine instead —
it is the setup gate this page opened with.

### The coupled form, and guard-gated jobs

The generation also reads the form the tree declares for
itself (issue #806), so a regeneration carries the tree's
stated decisions instead of reverting them.

A tree coupled to the harness — its `coupling.toml` names a
gameright partner it *consumes* (a partner entry carrying
`packages`) — generates the coupling's CI form. Every job
checks the partner out at its declared branch under
`.coupling/<dir>` and consumes its toolsets by path from
that checkout by running the tree's own coupling tool
(`tools/coupling.py path --partner-path … --partner …`
— the partner named, so the pass binds its path to that
partner alone) and putting the printed path set on the
job's PYTHONPATH: CI judges with the
partner's live main, the same tree a coupled workstation
judges with, and no job installs a published copy — or
any copy: consumption is the path form, and no install
stands between the tree and the checks (GR #2924). What
the path set carries is derived from the partner tree's own
declaration — its root project's pins read through the
pyprojects that carry them — so a distribution joining
the partner enters every coupled consumption with no
consuming tree's list changing by hand (issue #1004); the
declaration's `packages` remains the tree's statement of
what it consumes, the list the surface wiring reads. Setup-python caches pip keyed on
the coupling tool, and the version report names the
partner tree itself — the version its own declaration
carries, read from the checkout, beside the checkout's
HEAD. The
diff-driven jobs (changelog, prove) take the coupled shape:
the full checkout, the base ref read from the pull request
directly, pull requests only, and no second-judge fallback
(the fallback's premise is a published judge; the coupled
form has none). The declaration's optional `[ci]` table
carries the one CI fact no other declaration names:

```toml
[ci]
python = "3.13"   # the interpreter the generated jobs run
```

Absent, the jobs run the generator's standing default. The
generated-surfaces job, when the tree carries a surface with
a render, installs in the same form — the verify read is the
tree's tooling too.

The coupled form also stands each job on the install that
must run it (issue #826). A coupled install carries exactly
the toolsets the declaration's `packages` name, so a
surface the tree's files earn whose check a toolset the
declaration does not consume registers — the script-cap
check is the gameright-godot toolset's; the doc and prove
toolsets own theirs — is not wired: the job's own install
would not carry the command, and the job would be red from
its first run without saying anything about the tree, the
deps shape above on the toolset axis. The surface is still
detected and reported, a comment in the workflow stands
where its job would have stood, and the report names the
toolset to consume to wire it. The verify read names a
surface not verified on the same terms. The published form's
install carries every toolset, so its wiring is unchanged.

A tree that declares its guards — a `GUARD_INPUTS` registry
in its `tools/affected_tests.py`, naming which surfaces a
change can stale — generates the guard-gated shape for
every plain job whose surface the registry names (the
surface key's spelling in the registry is its own:
`code-map` is guarded as `code_map`). The job checks out at
depth 2, a gate step asks the guard tool whether this
change touches the surface's inputs, and everything after
the gate carries its verdict as a condition. A not-touched
job runs a skip-verdict step instead: a SKIPPED section in
the job summary, a warning annotation, and a companion
check run named `<job> — SKIPPED (not run)` with the
skipped conclusion, so the job's green reads as a skip in
the checks list, not a pass. Non-PR events always run the
check in full — the scoping is a pull-request property, and
the default branch stays the place the whole tree is
verified. The changelog and prove jobs are never gated: the
changelog check is diff-scoped by its own tooling, and the
prove umbrella is itself the selection. Where any job is
gated, the workflow also carries a concurrency block — a
pull request's superseded runs cancel; pushes to the
default branch never do.

Either declaration standing but unreadable — an unparseable
`coupling.toml`, a consuming partner missing its URL,
branch or directory, a coupling tool the tree does not
carry, a guard tool with no readable registry — is a
plain-words problem and the command writes nothing: the
generation stands on those declarations, so it reports a
broken one rather than defaulting past it. Before this
form existed, a coupled consumer's regeneration at landing
could not stand at all: the generated file carried none of
its stated shapes, so committing the render would
have reverted them, and the consumer's landing carry
judged the standing workflow's *correspondence* to the
generation instead. With the form generated, the workflow
is the generator's render there too, and the commit-time
regeneration (below) carries it like any other tree's.
