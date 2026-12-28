bump: minor
ship: yes
kind: added

The weekly changelog judge learns the landing-head assignment (GR #2306). A weekly change set whose head contains the base ref's tip — the landing head, where the merge act (`doc changelog land --merged`) performed the assignment on the head's own tree in the change's own course — now has its entry's carried label judged by recomputation: the landing planner re-run over the base chain must produce exactly that label for the entry, its prose and bump the working entry's own. A label the base chain's movement has overtaken is refused with the expected assignment named, the refusal carrying the cure (the working name restored, the act re-run on the landing head's tree); on every other head a carried weekly number keeps the standing form refusal, in its standing words. This is the opening DepthDriver's cure (DD #3015) lands through: a work PR merged up to its base carries its assignment in its own course, with no successor PR standing behind it.
