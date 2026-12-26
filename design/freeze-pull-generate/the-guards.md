# The guards

Status: record
Read when: freeze-pull-generate: the guards

- **Loop safety.** The render commit does not re-trigger the render:
  the workflow triggers on pushes whose changed paths exclude the
  generated surfaces, and the settle property bounds the rest — a
  render of a tree whose generated surfaces are current produces an
  empty diff and no commit.
- **A failed render lags surfaces, never breaks sources.** The merged
  source tree stands regardless; the generated copies sit one merge
  behind until the render is cured, and the failure stands on the
  workflow and in the journal where it is seen. Consumers that cannot
  tolerate the lag (the page) already read a fresh generation at
  deploy time.
- **The render commit's check is the render workflow's own green.**
  Its content is generated output of a tree whose sources passed the
  required checks at their PR; branch protection's required set is
  unchanged, and the render identity's direct push is the one path
  the record shows it taking (the retired auto-render workflow's
  specimens stand in the packet, Q6).
