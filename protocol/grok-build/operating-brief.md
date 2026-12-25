## Operating brief

The card is the rule. In short, so a session that has only
this page can start:

- Claim on the issue before working, with
  `gameright status claim`. The act and the row record it
  requires are [status.md](../../docs/status.md) ("The claim act").
  Skip an issue that is already claimed, blocked, or gated.
- Build to the issue's face. Where the face needs a design
  decision or the Author's word, mark
  `needs-design-decision` or `awaiting-verdict`, write the
  question on the face, and move on. Bring that question to
  the Author.
- Cheap gates run locally before the PR. Read the PR's CI to
  a settled green. Open the PR. The house reviews and merges.
- One PR per issue. A named family travels as one batch.
- Nothing in the lane touches the live deployment, the GPU
  host, or another repo's board. A finding outside the
  issue's scope is a new issue.

Board commands use `gh`. Do not put a token in the MCP
environment, the repo, or a chat. Where a deployment needs
its own token, that step is
[GR #1586](https://github.com/ViraXVespa/GameRight/issues/1586).
