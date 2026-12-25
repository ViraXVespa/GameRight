## The job table

Each job is stated as a goal: the outcome sentence that
stands true when the job is done. The goal is the job's
definition of done — a job whose goal does not stand is not
finished, however much it moved. The commands named under a
job are where it starts, not the whole of it.

| Job | Goal | Served by |
|---|---|---|
| size-sweep | Every live source file stands under the ship floor this repo declares, and every file in the sweep band has been split wherever whole functions could move without changing behaviour. | `gameright prove file-cap`, `gameright prove script-cap`, `gameright lint split`, `gameright look facade` |
| extract | Every duplicate the dupes check names has one owner, or stands confessed in the dupes allowlist with a written why, and the receiving owner stands under the floor with the moved code inside it. | `gameright prove dupes`, `gameright prove extract`, `gameright prove unused`, `gameright lint split` |
| relocate | Every file lives in the folder its owning system claims, and the code map, the routes and every reference name the tree as it now stands. | `gameright lint move`, `gameright doc code-map patch`, `gameright doc code-map check` |
| docs-sweep | Every doc stands under the byte budget of its tier, and every standing rule has exactly one canonical home, with pointers — never copies — everywhere else. | `gameright prove docs-size`, `gameright prove load-graph`, `gameright doc patch` |
| warnscan | The saved baseline names every warning the tree carries, and the work leaves no new warning against it — fixed warnings are reported as fixed, never silently dropped. | `gameright prove warnscan` |

The same table, as data — the block a job loop reads when
it routes a woken Refactorer to one job. It is written in
the subset shape `design/routes.yaml` and
`design/prove_rules.yaml` use; the prose table above and
this block are one table in two renderings, and an edit
that changes one changes the other in the same change.

```yaml
jobs:
  size-sweep:
    goal: Every live source file stands under the ship floor this repo declares, and every file in the sweep band has been split wherever whole functions could move without changing behaviour.
    tools: [gameright prove file-cap, gameright prove script-cap, gameright lint split, gameright look facade]
  extract:
    goal: Every duplicate the dupes check names has one owner, or stands confessed in the dupes allowlist with a written why, and the receiving owner stands under the floor with the moved code inside it.
    tools: [gameright prove dupes, gameright prove extract, gameright prove unused, gameright lint split]
  relocate:
    goal: Every file lives in the folder its owning system claims, and the code map, the routes and every reference name the tree as it now stands.
    tools: [gameright lint move, gameright doc code-map patch, gameright doc code-map check]
  docs-sweep:
    goal: Every doc stands under the byte budget of its tier, and every standing rule has exactly one canonical home, with pointers — never copies — everywhere else.
    tools: [gameright prove docs-size, gameright prove load-graph, gameright doc patch]
  warnscan:
    goal: The saved baseline names every warning the tree carries, and the work leaves no new warning against it — fixed warnings are reported as fixed, never silently dropped.
    tools: [gameright prove warnscan]
```
