# Cloud / Bot surface path

Status: protocol
Read when: running as a Cloud / Bot or Refactorer maintenance session over a branch and pull request

The agent implements the requested work. {{owner}} owns design and scope.
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer.

## Boot and routing

1. Read `protocol/worker.md` for shared worker law and proof rules, and `protocol/slice-cycle.md` for the shared slice cycle (batching, context breaks, verification, honest reporting).
2. For Refactorer maintenance sweeps, read `protocol/refactorer.md` and run `gameright status bot-status` to pick one queued job. One flow, one branch, one open Bot PR; never push `main`, never force-push shared branches, and never merge a PR.
3. Size-cap enforcement is enabled on this surface only (declared in `design/routes.yaml` under `surface_config`). Builders and Web sessions never see size-cap enforcement.

## Work and finish

- Commit per cause cluster or per job; one PR carries the batch. Fetch and pull before every push.
- Ask {{owner}} before creating a new tool, opening a second unrelated topic, or taking any externally visible action not explicitly requested.
- Batch fixes of the same kind, run `gameright prove` checks once per batch, and report "gates pass", never "proved".
- After pushing, report changed files, check verdicts, rough edges, and any remaining work, then stop.
