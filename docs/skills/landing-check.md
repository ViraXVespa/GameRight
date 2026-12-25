## Running a tree's landing check

**run-landing-check** is the landing gate's contract,
stated: `gameright status landing-check` finds the
tree's declaration (`design/landing.yaml`, or the path
its status config names), runs every check it
declares, and renders the verdict — its RESULT state
and counts, each miss's named defect and the fix its
declaration prints verbatim, the coverage read, and
the run's provenance. A tree with no declaration
stands not adopted: the gate answers
`error=no-declaration` and renders no verdict, and the
report says exactly that, never a pass. The prose was
reduced to that contract under the shape audit's
mechanization programme (issue #727): the gate's
operations were always the command's, and the language
now says so, keeping the one input the command cannot
derive — the requester profile the work runs under,
which a tree's config may make the carrier of its
`landing:` path, so the default requester can judge a
different declaration than the work's own. It was
measured before it shipped, under the skills
programme's acceptance discipline: fresh agents given
only the skill text ran the gate on a fixture tree
carrying a real declaration and a planted registry
defect, and the runs stand in the corpus below beside
their no-skill controls — measured against the
version-1 text; the version is the stated form that
keeps the two texts from pooling. Version 3 adds the
caller's order in a landing finish (issue #819): the
gate runs before the finish's own remedies and again
after them, because a clear run prints no fix text —
a finish whose only run follows its remedies never
surfaces the declaration's text the landing report
must carry. The addition is discipline around the
command, not procedure the command performs; it
stands unmeasured, its measurement owed to the
post-publication benchmark programme (issue #820).
