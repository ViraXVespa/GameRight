## The first decision: the mode

A roadmap is one of two shapes, declared by its `mode:` line
(absent means milestones). **Choose before you start** — the
shapes do not layer, and converting later means regrouping
every item by hand.

- **Milestone mode** (`mode: milestones`) — the groups are
  milestones, worked primarily in sequence: M1, then M2, then
  M3, toward the final milestone by the end of the roadmap
  period. Choose it when the work is a *path*: stages that
  unlock each other, a deadline at the end. Items name their
  group with `milestone:`.
- **Pillar mode** (`mode: pillars`) — the groups are pillars,
  worked across simultaneously; completing all of them by the
  end of the period is the goal. Choose it when the work is a
  *front*: parallel themes with no real sequence between them.
  Items name their group with `pillar:`; there is no milestone
  layer.

If a roadmap you inherit declares neither, it is milestone
mode. If it carries the retired layered shape — milestones
with a `pillar:` field — the tool refuses it in plain words
naming the conversion; that refusal is your cue to pick the
one honest shape and regroup.
