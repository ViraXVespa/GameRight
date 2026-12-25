## The format

A skill file opens with a title and a four-line header, then
the procedure:

```markdown
# <Title>
Skill: <name — the filename without .md>
Version: <integer — bumped whenever the text changes>
Applies when: <one line — the trigger, in plain words>
Summary: <one line>
Routes: <optional — the routes served: local, cloud, web>

<the procedure>
```

The `Routes:` line is the one optional header line. Its
vocabulary is closed — `local`, `cloud`, `web` — and the
store refuses anything else in plain words: routes, never
agent brands. A variant file is named `<name>.<route>.md`
beside its base; its `Skill:` line names the base skill and
its `Routes:` line names only its own route, while the
base's `Routes:` line names every route the skill serves,
variants included. A variant is a whole skill under the
same budgets, never a patch over the base text — where the
routes need materially different *operations* rather than
different forms, that is two skills, not a variant.

Two budgets keep a skill loadable whole, and the test suite
enforces both: at most **4,000 bytes** and at most **30
lines** (the contract's stdout budget — the reason a printed
skill is never cut off). Write the procedure the way the
first skill is written: numbered steps, each one an action
with its command or its rule, no background reading, no
pointers elsewhere for anything the operation needs.
