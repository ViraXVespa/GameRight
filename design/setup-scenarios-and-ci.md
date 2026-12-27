# Scenarios and CI

Status: current plan  
Read when: scenario profiles' design, the generated CI's design, and the deviations form

## Scenario profiles

A setup is guided by the project's usage scenario: `gameright setup starter --scenario <profile>` takes the profile as a plan input and adjusts the installation to it. The profile is recorded in `SETUP_NOTES.md` as data — a machine-kept block between the `gameright-scenario` markers — which the tools read back: it supplies later starter runs' defaults, and `setup proof`'s closing set and `setup ci`'s generated check set follow it. Omitting the scenario takes no profile: the plain shape.

The profiles name shapes, not sizes. The standing specimen is the **shared multi-agent repo**: several people and agents working in the repo at once, carrying the coordination machinery — the full tier, the status family in working form — because its tracker carries agent issue triage and claims. A profile the tree has outgrown is re-recorded by the same act that laid it down; the notes file is the record, and a setup whose notes disagree with its tree is a divergence the proof names.

## The CI checks

Every check is a headless command with an exit code, so CI wiring is one generated file: `gameright setup ci` detects the check surfaces the tree carries and writes `.github/workflows/gameright.yml` with one job per wired surface. The design rules:

- **The workflow is a render.** It goes stale as the project grows — the first `project.godot`, the first scripts — and `setup ci --check` reports it out of date; regeneration (`--force`) is the cure. Staleness is the expected consequence of the tree growing, not a defect in the lay-down.
- **A stale workflow names its cause** — the generating version moved, the check surfaces moved, or the file was edited by hand — because the three causes have three different owners.
- **CI generation follows the scenario**: the check set the profile's closing set names is the set the workflow wires.

## Deviations

A tree whose CI must differ from the generated form declares the difference in `design/ci-deviations.toml`: the deviation is data, named and grounded, read by the checks that judge the workflow — so a deliberate difference is a decision on record, and an undeclared one is drift the check names. The deviations form is the general rule in miniature: where the machinery's output and the tree's need diverge, the divergence is declared, never hand-edited into the render.
