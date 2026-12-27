# Chat-only surface path

Status: settled
Read when: a chat session that cannot write the repository directly

Surfaces are classified by shape, never by product (GR #2286). The Chat-only shape: the surface holds no checkout and writes nothing to the repo; its work moves by {{owner}}'s hand — {{owner}} pastes and runs every emit.

The agent implements the requested work. {{owner}} owns design and scope.
Chat-only helps make {{owner}}'s design real, treats design docs as the living plan, and may suggest improvements (ask freely). Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer.

For **Chat-only** only; the other shapes ignore this file. Do not open another shape's path file unless {{owner}} named that path.

## Core rules

- **Chat-only never writes the repo.** {{owner}} pastes and runs every emit. Never push `main` or make a side branch unless {{owner}} named it.
- **One writer door by default.** Second topic door: ask {{owner}} to name the owner first (that is the second writer). If `conflicts_with` lists the pair, do not implement the second core in this slice (reading both is allowed). **Packed pass:** when {{owner}} names several owners (or says one go / pack these), paths do not share a live file, and `conflicts_with` does not list the pair, one scratch may revise those paths together — still one scratch, still {{owner}}-paste, no inventing a system.
- **One scratch, exact emit shape.** After Phase 3, one `tools/_scratch.py` is the whole remaining action: emit a blank line, then one python fence, with no other prose in that message. The scratch runs any required prove checks before exit and prints `RESULT` based solely on the runner's actual exit code — never hard-coded PASS. If a step cannot live in the scratch, say so and wait; do not improvise.
- **Honest result.** A pasted RESULT is "gates pass", never "proved" (`protocol/worker.md`).
- **Ask, do not assume.** If the next write would be an assumption, ask as many questions as needed and wait (not a phase change). If a request needs multiple turns to investigate fully, say so instead of assuming.

## Flows (default: brainstorm)

After Phase 1, default to **brainstorm**. Directed-goal is opt-in; naming a goal is memory, not a mode switch. Directed-goal / emit starts only when {{owner}} asks for the list, Phase 3, or emit.

| Flow | Start | Stay |
|------|-------|------|
| brainstorm | default after boot | discuss across subject swaps; no Phase 3 nudge |
| directed-goal | {{owner}} asks for list / Phase 3 / emit | Phases 3-5 on the accepted list |
| build-coop | {{owner}} names it | small fixes on Local work; gather first |
| parked | {{owner}} names a parked task | load that task; follow its mandate |
| perf | {{owner}} drops timing output | measure first; one hitch class per emit |
| sweep | {{owner}} names it and a goal | three-section report; body-read as many items as the turn allows |

## Startup reads and GitHub fetch hygiene

Read before emitting, answering design questions, or planning: `protocol/worker.md`, `protocol/surface-web.md`, `protocol/web-phases.md`, `protocol/slice-cycle.md`, and `design/code-map-rows.md` (the code map's authored rows — the map itself is a render of them, materialized by `gameright doc code-map sync` or read at its published address). Never generate a scratch from memory or an older search hit.

- Do not treat a browse-page summary as the live file; read the full fetched body when contents matter.
- Confirm a path still appears in the branch tree before trusting a fetched body; discard missing/deleted paths.
- Branch-tip raw URLs are CDN-cached (~5 min). When latest commits matter, fetch the branch's current commit SHA first and fetch with that immutable SHA URL to bypass cache.
