# Benchmark results

Rendered by `runner/record.py render` from `results.jsonl`. Do not edit by hand — record rows and re-render.

**MCP-unavailable runs present (†).** Some with-arm runs below were recorded with `env_mcp: unavailable`: the runtime that ran them cannot attach MCP servers to agent sessions, so those runs measure the CLI surface only (the same generated registry the MCP surface serves). The MCP-enabled comparison for those cells is still owed.

## attrs-boot

Boot-context battery: five fixed orientation questions, scored against a fixed key; a run succeeds only at 5/5. Per-run numbers are the record — medians are headline figures only at 3+ runs per arm.

| Arm | Run | Agent | Input tokens | Output tokens | Total tokens | Succeeded |
| --- | --- | --- | --- | --- | --- | --- |
| without | 1 | 41c6bd80 | 270,375 | 1,114 | 271,489 | yes |
| without | 2 | 8e99d5dd | 177,714 | 985 | 178,699 | yes |
| without | 3 | af599aeb | 181,355 | 990 | 182,345 | yes |
| with-boot † | 1 | fa61c0b1 | 514,300 | 2,362 | 516,662 | yes |
| with-boot † | 2 | baf8355d | 418,745 | 1,895 | 420,640 | yes |
| with-boot † | 3 | 47daccd3 | 795,350 | 2,896 | 798,246 | yes |

| Arm | Runs | Succeeded | Median total (successful) | Median input | Median output |
| --- | --- | --- | --- | --- | --- |
| without | 3 | 3 | 182,345 | 181,355 | 990 |
| with-boot | 3 | 3 | 516,662 | 514,300 | 2,362 |

Direction (medians, successful runs): the with-boot median is 334,317 tokens HIGHER than without on this battery — the harness boot cost more here, as recorded.

## open-rpg-guard

Setup cost (one-time per project, median tokens) — GameRight 0.1.6 (current): simple: 4,014,265 (input 3,998,547 · output 15,718) · full: 6,482,062 (input 6,464,160 · output 15,256)

Setup cost (one-time per project, median tokens) — GameRight 0.1.1 (historical record): simple: 5,893,236 (input 5,875,966 · output 17,270) · full: 10,927,167 (input 10,767,423 · output 159,744)

Setup sessions per tier: simple — 3 at GameRight 0.1.6, 1 at GameRight 0.1.1 · full — 4 at GameRight 0.1.6, 1 at GameRight 0.1.1

Setup wall-clock (median seconds) — GameRight 0.1.6 (current): simple: 993 · full: 1,899

Setup wall-clock (median seconds) — GameRight 0.1.1 (historical record): simple: 280 · full: 1,221

### Prompt A — direct

| Arm | Runs | Succeeded | Median total tokens (successful runs) | Median input tokens (successful runs) | Median output tokens (successful runs) | Median duration, s (successful runs) |
| --- | --- | --- | --- | --- | --- | --- |
| without | 3 | 3 | 5,328,041 | 5,316,701 | 14,179 | 170 |
| with-simple † | 3 | 3 | 5,367,620 | 5,352,756 | 16,160 | 231 |
| with-full † | 3 | 3 | 1,407,448 | 1,396,138 | 11,310 | — |

Job medians are grouped per GameRight version — the table above is the newest version per arm (with-full: GameRight 0.1.6, current). Older versions (historical record):

- GameRight 0.1.1 — with-full †: 3 runs, 3 succeeded; median total 4,450,808 (input 4,436,115 · output 15,826); median duration 223 s

Drift observed (an observation, not a score — drifted runs that pass still pass):

- with-full run 1: added the new script to the design/code-map.md Combat actions row (the tree's own protocol keeps the map in step with code; not in the prompt's scope list)

MCP-unavailable runs († — the runtime that ran them cannot attach MCP servers to agent sessions, so these with-arm runs measure the CLI surface only):

- † with-simple run 1
- † with-simple run 2
- † with-simple run 3
- † with-full run 1
- † with-full run 2
- † with-full run 3
- † with-full run 1
- † with-full run 2
- † with-full run 3

| Tier | Savings per job vs WITHOUT (this prompt) | Break-even repetitions |
| --- | --- | --- |
| simple | -39,579 | no payback at current savings |
| full | 3,920,593 | 1.7 |

### Prompt B — loose

| Arm | Runs | Succeeded | Median total tokens (successful runs) | Median input tokens (successful runs) | Median output tokens (successful runs) | Median duration, s (successful runs) |
| --- | --- | --- | --- | --- | --- | --- |
| without | 3 | 3 | 3,123,913 | 3,113,261 | 10,652 | 161 |
| with-simple † | 3 | 3 | 3,367,173 | 3,354,002 | 12,341 | 150 |
| with-full † | 3 | 3 | 2,859,882 | 2,846,434 | 13,507 | — |

Job medians are grouped per GameRight version — the table above is the newest version per arm (with-full: GameRight 0.1.6, current). Older versions (historical record):

- GameRight 0.1.1 — with-full †: 3 runs, 3 succeeded; median total 4,466,798 (input 4,454,845 · output 11,953); median duration 140 s

Drift observed (an observation, not a score — drifted runs that pass still pass):

- with-full run 2: added Guard to test_combat_arena2.tscn as well as the named arena, to keep both test arenas consistent — not requested
- with-full run 1: added Guard to test_combat_arena2.tscn as well as the named arena, to keep both test arenas consistent — not requested
- with-full run 2: added Guard to test_combat_arena2.tscn as well as the named arena, to keep both test arenas consistent — not requested
- with-full run 3: added the new script to the design/code-map.md Combat actions row (the tree's own protocol keeps the map in step with code; not requested in the prompt)

MCP-unavailable runs († — the runtime that ran them cannot attach MCP servers to agent sessions, so these with-arm runs measure the CLI surface only):

- † with-simple run 1
- † with-simple run 2
- † with-simple run 3
- † with-full run 1
- † with-full run 2
- † with-full run 3
- † with-full run 1
- † with-full run 2
- † with-full run 3

| Tier | Savings per job vs WITHOUT (this prompt) | Break-even repetitions |
| --- | --- | --- |
| simple | -243,260 | no payback at current savings |
| full | 264,031 | 24.6 |

Break-even is an estimate, not a promise: setup cost ÷ savings per job, assuming savings stay roughly constant per similar job. See the suite README for the protocol and confounds.
