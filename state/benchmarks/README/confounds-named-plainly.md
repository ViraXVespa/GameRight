## Confounds, named plainly

- **One repo + one job is an anecdote generator.** Results from the first
  subject say something about that repo and that job. They generalize
  only as more subjects and jobs are added; the suite is structured so
  adding one is a new folder under `subjects/`, not a redesign.
- **Agent variance is large.** A single run per arm proves nothing;
  hence medians over ≥3 runs, and success rates beside every token figure.
- **Prompt sensitivity.** Both job prompts are fixed and published with
  the subject, and wording is treated as a studied variable (the A/B
  matrix) rather than a hidden one — but a third phrasing could still
  move both arms, and the setup prompt is the published canonical
  prompt, hash-recorded per setup row.
- **The setup cost is itself one agent session per tier** and carries the
  same variance; if several setup sessions are ever run for a tier, the
  summary uses their median.
- **Input tokens include context re-reads**, so longer sessions compound.
  That is the honest consumption figure, and it is identical across arms.
- **The with-arms' advantage includes the setup's artifacts** (routes,
  code map, changelog scaffolding). That is the point of the harness —
  and its cost is charged openly through the payback estimate rather
  than hidden.
- **Environment parity matters**: same machine class, same model, same
  harness for every arm of a trial batch — and the per-arm surface
  control above is part of parity, verified per run, not assumed. A
  contaminated WITHOUT arm (either surface reachable) or a with-arm run
  on a silently-dead MCP surface invalidates the run.
- **Subject seams are recorded, not smoothed over.** Each subject record
  names the places where the subject and the harness do not fit cleanly
  (layout assumptions, parser limits), because those seams are part of
  what a real adopter would hit.
- **Fabricated subjects measure fabricated shapes.** The flow subjects
  are tiny planted trees (2–3.5 KB), the prove subjects small planted
  projects (8–12 KB), and the pack fixtures synthetic single-purpose
  trees built around stated caps. Those corpora's numbers are
  internally honest — graded from disk against planted ground truth —
  and their reach is the shapes they measure: they say how the harness
  performs on trees like their fixtures, not on a real adopter's repo.
  The main suite's subjects are real, realistically scaled trees, and
  its numbers carry that reach. Each summary's header carries its
  corpus's scope, so the reach is stated where the numbers are read.
