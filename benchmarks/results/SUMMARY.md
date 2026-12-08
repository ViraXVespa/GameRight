# Benchmark results

Rendered by `runner/record.py render` from `results.jsonl`. Do not edit by hand — record rows and re-render.

**MCP-unavailable runs present (†).** Some with-arm runs below were recorded with `env_mcp: unavailable`: the runtime that ran them cannot attach MCP servers to agent sessions, so those runs measure the CLI surface only (the same generated registry the MCP surface serves). The MCP-enabled comparison for those cells is still owed.

## open-rpg-guard

Setup cost (one-time per project, median tokens): simple: 5,893,236 (input 5,875,966 · output 17,270) · full: 10,927,167 (input 10,767,423 · output 159,744)

Setup wall-clock (median seconds): simple: 280 · full: 1,221

### Prompt A — direct

| Arm | Runs | Succeeded | Median total tokens (successful runs) | Median input tokens (successful runs) | Median output tokens (successful runs) | Median duration, s (successful runs) |
| --- | --- | --- | --- | --- | --- | --- |
| without | 3 | 3 | 5,328,041 | 5,316,701 | 14,179 | 170 |
| with-simple † | 3 | 3 | 5,367,620 | 5,352,756 | 16,160 | 231 |
| with-full † | 3 | 3 | 4,450,808 | 4,436,115 | 15,826 | 223 |

MCP-unavailable runs († — the runtime that ran them cannot attach MCP servers to agent sessions, so these with-arm runs measure the CLI surface only):

- † with-simple run 1
- † with-simple run 2
- † with-simple run 3
- † with-full run 1
- † with-full run 2
- † with-full run 3

| Tier | Savings per job vs WITHOUT (this prompt) | Break-even repetitions |
| --- | --- | --- |
| simple | -39,579 | no payback at current savings |
| full | 877,233 | 12.5 |

### Prompt B — loose

| Arm | Runs | Succeeded | Median total tokens (successful runs) | Median input tokens (successful runs) | Median output tokens (successful runs) | Median duration, s (successful runs) |
| --- | --- | --- | --- | --- | --- | --- |
| without | 3 | 3 | 3,123,913 | 3,113,261 | 10,652 | 161 |
| with-simple † | 3 | 3 | 3,367,173 | 3,354,002 | 12,341 | 150 |
| with-full † | 3 | 3 | 4,466,798 | 4,454,845 | 11,953 | 140 |

Drift observed (an observation, not a score — drifted runs that pass still pass):

- with-full run 2: added Guard to test_combat_arena2.tscn as well as the named arena, to keep both test arenas consistent — not requested

MCP-unavailable runs († — the runtime that ran them cannot attach MCP servers to agent sessions, so these with-arm runs measure the CLI surface only):

- † with-simple run 1
- † with-simple run 2
- † with-simple run 3
- † with-full run 1
- † with-full run 2
- † with-full run 3

| Tier | Savings per job vs WITHOUT (this prompt) | Break-even repetitions |
| --- | --- | --- |
| simple | -243,260 | no payback at current savings |
| full | -1,342,885 | no payback at current savings |

Break-even is an estimate, not a promise: setup cost ÷ savings per job, assuming savings stay roughly constant per similar job. See the suite README for the protocol and confounds.
