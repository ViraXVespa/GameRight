## `gameright status packet`: the report-ready progress packet

One run polls the watched repos through the `gh` CLI and writes
one JSON packet: per repo, issues created and closed since the
requester's last run, issues still open, PRs merged since then,
PRs currently open, and — from a configured local checkout —
the roadmap's progress (counted done/total, the holding pen,
stretch state, deadline and pace). Windows are per-requester
watermarks, so one agent's pull never consumes another's delta;
a failed read never advances a watermark; a first run is a
baseline. Output is one rolling `status-packet.json` or an
archive of stamped packets, per the watching tree's
`design/status.yaml`. The full guide — configuration, the
packet's fields, the roadmap read — is [status.md](../status.md).

```
gameright status packet                        # the default requester, configured pool
gameright status packet --requester hub        # a saved profile: its pool, its window
gameright status packet --repo owner/name      # an ad-hoc pool for this run
gameright status packet --dry-run              # build and summarise; write nothing
```
