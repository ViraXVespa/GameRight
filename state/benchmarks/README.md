# GameRight token-efficiency benchmarks

GameRight's headline claim is that an agent working **with** the harness spends
fewer tokens than the same agent working with plain shell/grep/file tools.
This suite is the honest, repeatable test of that claim: the same job, on the
same real codebase, run under three arms —

- **WITHOUT** — a pristine clone of the subject repo, plain tools only.
- **WITH-SIMPLE** — the same clone after a *simple* GameRight adoption
  (incremental, no restructuring).
- **WITH-FULL** — the same clone after a *full* GameRight adoption (opt-in
  restructuring into GameRight's layout, for full savings).

The working hypothesis — stated as a hypothesis, not a conclusion — is that
full adoption costs more up front than simple adoption and saves more per
job. This benchmark exists to test whether that is true. It is equally
possible that simple adoption captures most of the savings, or that on a
given job the harness does not pay for itself at all; the suite reports
whatever the runs show.

Nothing in this directory is shipped in the GameRight packages. It is repo
tooling: subjects, checks, a runner, and the results record.

**The suite is self-contained with this repo** (the project owner's
architecture ruling, 2026-12-13: "all of this benchmark stuff should be
specific to the GameRight repo"). Machinery, subjects, and procedure live
in the repo; everything else the suite needs — subject trees, golden
setup snapshots, run state, and the scorer-side key custody (#483) —
lives in the repo-defined work area, `benchmarks/work/` under the repo
root: never committed (gitignored), and never scattered across a
machine's home directories. The runner derives that root from its own
location, so any clone on any machine resolves its own; `--work-root`
and `$GAMERIGHT_BENCH_WORK` override it deliberately. The pre-ruling
sprawl (suite state in home-directory folders outside any repo) is the
counterexample this retires; recorded rows and historical notes that
name those paths stand as history. A campaign is run from the suite's
standing checkout — the checkout whose work area holds the standing
state (state/benchmarks/work/README.md): a fresh clone's work area starts
empty by design, its goldens read as not standing and the attrs tree
does not stand there, so a fresh clone is a code checkout, never a
campaign seat.

## Topic pages

| Page | What it answers |
| --- | --- |
| [the-measurement-source.md](README/the-measurement-source.md) | The measurement source |
| [the-instrument-is-named.md](README/the-instrument-is-named.md) | The instrument is named |
| [the-godot-version-is-recorded-not-staged.md](README/the-godot-version-is-recorded-not-staged.md) | The Godot version is recorded, not staged |
| [arms-and-starting-states.md](README/arms-and-starting-states.md) | Arms and starting states |
| [prompt-discipline-and-the-two-prompt-matrix.md](README/prompt-discipline-and-the-two-prompt-matrix.md) | Prompt discipline — and the two-prompt matrix |
| [the-install-topology-the-with-arm-install-belongs-to-the-run.md](README/the-install-topology-the-with-arm-install-belongs-to-the-run.md) | The install topology — the with-arm install belongs to the run |
| [which-version-a-setup-installs-the-subject-s-pin-governs.md](README/which-version-a-setup-installs-the-subject-s-pin-governs.md) | Which version a setup installs — the subject's pin governs |
| [environment-control.md](README/environment-control.md) | Environment control (verified per run, recorded per row) |
| [setup-phase.md](README/setup-phase.md) | The setup phase (a measured cost, per tier) |
| [setup-phase-provenance.md](README/setup-phase-provenance.md) | Setup-phase provenance, snapshots, dependency and the full tier |
| [running-trials.md](README/running-trials.md) | Running trials (the procedure) |
| [campaign-state.md](README/campaign-state.md) | Campaign state (derived, not transcribed) |
| [scoring-keys-scorer-side-custody.md](README/scoring-keys-scorer-side-custody.md) | Scoring keys: scorer-side custody |
| [aggregation-and-the-payback-estimate.md](README/aggregation-and-the-payback-estimate.md) | Aggregation and the payback estimate |
| [the-cell-matrix.md](README/the-cell-matrix.md) | The cell matrix |
| [publication-rule.md](README/publication-rule.md) | Publication rule |
| [certification-passes-the-measured-share-rule.md](README/certification-passes-the-measured-share-rule.md) | Certification passes: the measured-share rule |
| [confounds-named-plainly.md](README/confounds-named-plainly.md) | Confounds, named plainly |
| [layout.md](README/layout.md) | Layout |
| [the-skills-corpus.md](README/the-skills-corpus.md) | The skills corpus |
| [the-pack-programme.md](README/the-pack-programme.md) | The pack programme |
