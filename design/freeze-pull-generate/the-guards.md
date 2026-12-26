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
  unchanged. What the record's specimens show about the commit path
  is narrower than the design's intent (the-decision.md): all ten
  "Regenerate surfaces (gameright setup ci)" commits on main
  2026-12-17→19 arrived through merge commits — none stands in
  main's first-parent chain — and every one's check runs are
  `pull_request` events, on PR heads that reached main through
  their PRs' merges. No specimen shows a CI identity pushing a
  render commit directly to protected main. A consumer of this
  form prices its commit path against branch protection as it
  stands on its own repo: a direct push whose tip lacks the
  required status checks will be declined (GH006), and where a
  required context is producible only by a `pull_request` event,
  no direct push can ever carry the full set — DepthDriver's
  `claim-check` is that specimen, and its cure moved the render
  to serve time (DD #2549; the question stands at GR #1403 (3)).
