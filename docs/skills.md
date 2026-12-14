# Agent skills

Part of [GameRight](../README.md). GameRight bundles **agent
skills**: short procedures an agent loads whole and follows
start to finish, for the operations whose handling is not in
any check. A check measures — `gameright prove file-cap`
names a file over its floor — and stops. The skill that
belongs with it says what to do about the measurement. The
first bundled skill is **oversized-files**: bring an over-cap
file under its floor by moving whole functions behind a
facade, with no behaviour change, proved before and after.

## Loading a skill

```sh
gameright doc skills                    # list the bundled skills
gameright doc skills oversized-files    # print one, whole
```

The list names each skill, its version, and the line that
says when it applies. Printing a skill gives its full text —
skills are sized to print entire inside the tool contract's
stdout budget, never truncated. The same surface is on the
MCP server as the `skills` op of the `gameright_doc` root
(read-only), so an agent attached over MCP discovers it
through `orient` like every other op.

Load a skill when its applies-when line matches the work in
front of you, then follow it as written: a skill is
self-contained — the whole process, start to finish, with no
other reading required.

## The flow's step languages

The store also carries the GUIP flow's step languages
([the flow](flow.md)): `flow-gather-assembly` and
`flow-gather-agent` (the gather step's two arms),
`flow-understand`, `flow-implement` and `flow-prove`, plus
the terse variants `flow-gather-agent-terse` and
`flow-understand-terse`. They are skills in the same format
and budgets: a step's language is the text that tells the
step what it is, and a flow declaration references it by name
(`gameright doc skills flow-understand` prints one whole).
Variants are how the flow's wording is experimented on — a
declaration or an experiment descriptor selects one per step,
and because a step's contract lives in its declaration, a
variant changes wording only. The agent steps' languages
declare the routes they serve (`Routes: local, cloud`): the
routes whose agents can work a tree.

## The Prove setup skills

Two skills cover Prove's setup operations.
**stand-up-prove-coverage** takes a project from a code
map and no cases to the coverage read's four zeros —
every area stood for by a live, routed, proved case,
every shot state reached or skipped with its reason —
declaring cases in the areas' own terms, using the
derived `shot-<flow>` identities where they serve, and
judging with evidence rather than exit codes alone.
**add-prove-case** adds one case to a standing setup:
the new area, behaviour or flow gets a case that covers
a real area, routes on real paths, and stands proved in
the ledger before it is called added. Both were measured
before they shipped, under the skills programme's
acceptance discipline: fresh agents given only the skill
text performed each operation on a fixture project, the
shipped coverage read scored the result, and the runs
stand in the corpus below beside their no-skill controls.

## Where skills live

One Markdown file per skill, in gameright-core's package
data (`gameright/core/data/skills/` inside the installed
distribution; `packages/gameright-core/src/gameright/core/data/skills/`
in the repo). Core carries them because core is the one
distribution every install includes — the skills surface
exists on a core-only install exactly as on the full
metapackage. The `doc skills` list is derived from the
packaged files at run time; there is no hand-kept index.

These are GameRight's own procedures, for any agent in any
tree. A project's *own* skills are a different surface: the
starter's opt-in `skills` module lays down a project's
`protocol/skills.md`, teaching the project to package its
role workflows — project skills refine or supersede bundled
ones inside their own tree.

## The format

A skill file opens with a title and a four-line header, then
the procedure:

```markdown
# <Title>
Skill: <name — the filename without .md>
Version: <integer — bumped whenever the text changes>
Applies when: <one line — the trigger, in plain words>
Summary: <one line>

<the procedure>
```

Two budgets keep a skill loadable whole, and the test suite
enforces both: at most **4,000 bytes** and at most **30
lines** (the contract's stdout budget — the reason a printed
skill is never cut off). Write the procedure the way the
first skill is written: numbered steps, each one an action
with its command or its rule, no background reading, no
pointers elsewhere for anything the operation needs.

## Adding a skill

Add one file under `data/skills/` in the format above, plus
the changelog entry every change owes. No registry, code or
index edit is needed — the command derives its list from the
package contents, and the format tests fail a file whose
header is malformed or whose size breaks the budgets.
Whether a new skill *earns* its place is measured, not
assumed: the skills programme keeps a benchmark corpus
(`benchmarks/results/skills.jsonl`, with its rendered
summary) recording with-skill and without-skill runs of the
operations the skills cover — tokens, steps, extra reads and
completion — so a skill that does not streamline its
operation is a measured fact, not an opinion.
