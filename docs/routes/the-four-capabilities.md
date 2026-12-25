## The four capabilities

- **Reach** — where the agent runs relative to your
  machine: `local` (your own environment and credentials),
  `hosted` (a provider workspace), or `none` (a chat surface
  with no environment at all).
- **Code access** — what it may do to the checkout:
  `write` (edits it directly), `propose` (produces branches
  and pull requests it cannot land itself), `emit`
  (produces artefacts — file bodies, scripts — that a human
  or another agent applies), or `none`.
- **Execution** — whether it runs the project's tools and
  checks itself: `full`, `host-mediated` (a human or host
  runs what it emits and pastes the results back), or
  `none`.
- **Persistence** — what survives between its sessions:
  `workspace` (a durable checkout or disk) or `session`
  (the conversation only).
