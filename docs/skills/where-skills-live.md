## Where skills live

One Markdown file per skill, in gameright-core's package
data (`gameright/core/data/skills/` inside the installed
distribution; `packages/gameright-core/src/gameright/core/data/skills/`
in the repo). Packs live beside them, one file per pack in
`data/skill-packs/`, in the same plain-header discipline.
Core carries them because core is the one
distribution every install includes — the skills surface
exists on a core-only install exactly as on the full
metapackage. The `doc skills` list is derived from the
packaged files at run time; there is no hand-kept index.

The packaged files are the one source; how a skill
reaches an agent is placement. A route profile that
declares a skills placement (issue #947) has the starter
render every bundled skill serving its route into the
agent's own native skill location — `.claude/skills/`,
`.grok/skills/`, `.opencode/skills/`, `.agents/skills/`
in the shipped examples — as a folder holding a
`SKILL.md` in the agents' shared skill format, generated
from the packaged source and read back by the drift check
like every other generated surface. `doc skills` remains
the print form: what a person reads, and the fallback
where no profile places skills.

These are GameRight's own procedures, for any agent in any
tree. A project's *own* skills are a different surface: the
starter's opt-in `skills` module lays down a project's
`protocol/skills.md`, teaching the project to package its
role workflows — project skills refine or supersede bundled
ones inside their own tree.
