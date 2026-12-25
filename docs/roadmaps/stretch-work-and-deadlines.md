## Stretch work and deadlines

**Stretch** is the bonus beyond the plan. Mark a group or an
item `stretch: true` (an item is stretch when it or its group
is):

```bash
gameright doc roadmap milestone --id M4 --title "Bonus round" --stretch true
gameright doc roadmap set --id side-quest --stretch true
```

While any non-stretch item is open, stretch work is **excluded
from every total, percentage and the badge**, and shown
separately — "beyond the plan". When the last non-stretch item
completes, the roadmap enters its **stretch phase**: stretch
work joins the counts and the summaries say so. In milestone
mode this is the set-milestone-plus-bonus shape; in pillar
mode, stretch pillars track side work to pick up
opportunistically or after the normal pillars clear.

**Deadlines**: give the roadmap a period with top-level dates
in the source:

```yaml
mode: milestones
start: 2026-01-01
deadline: 2026-03-31
```

(Per-group `by: YYYY-MM-DD` dates exist too, but they are
display-only targets.) With both dates set, `list`, `show`
with no `--id`, and `ROADMAP.md` carry a **pace read**, always
labelled an estimate: expected progress by now against actual
— ahead / on pace / behind by ~N items — plus an estimated
completion date from the current burn rate. Deadline only:
days remaining, items remaining, and the rate needed, with no
verdict. Nothing completed yet: "no pace yet", no invented
date. Treat the read as what it says it is — a fussy
estimation that counts pieces, not difficulty. The pace
section of `ROADMAP.md` is a dated snapshot and never counts
as the document being behind; the landing regeneration
refreshes it with the rest.
