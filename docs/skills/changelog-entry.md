## Writing a changelog entry

**write-changelog-entry** carries the changelog scheme's
entry discipline: read the repo's mode and its pool with
`doc changelog next` — reading its scope line: the
derivation anchors to the base the check judges (the
remote's default branch, discovered; a `--base-ref`
names another) — then write the fence-less
entry with an honest bump and ship, and pass
`doc changelog check`. In a pooled repo the entry's name is
the pool's derived version, not the change's own step; in a
sequential repo the entry carries the versionless working
name, and its number is an auto-increment assignment the
landing step gives it from the live chain when the change
lands — authoring claims no number, so concurrent entries
have nothing to collide over. It was measured before it shipped, under the same
acceptance discipline as the Prove setup skills: on a pooled
fixture whose standing pool derived 0.10.0 over a base of
0.9.2, the agent given only the skill named its entry with
the derived label and finished in 9 steps, against the
no-skill control's 18; a third agent, given no skill, found
this one through `doc skills` on its own and completed from
it. The runs stand in the corpus below.
