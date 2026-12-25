# Before and after promo shots
Skill: promo-shots
Version: 1
Applies when: the owner asks for before and after promo clips between two refs, or a configured week-start or week-merge trigger fires
Summary: Record before and after clips of the visible changes between two refs from the scenario catalog, and draft a post for the owner's approval.
Routes: local, cloud

The two refs come from the request; week triggers are optional project configuration. Read-only on the repo: never commit, push, switch the shared checkout's branch, or edit code or docs. Shots are planned around what changed, not a fixed set.

1. Fetch. Run one recording at a time on a shared machine.
2. Change list: changelog entries between the refs, the PR title and body, the diff stat, and commit subjects.
3. Net change only: keep what differs between the refs as players see it. A feature added and removed between them never shipped; drop it. Check each candidate exists at the later ref.
4. Classify each change: world or visual, UI, gameplay, or invisible (tooling, docs, refactors). Drop invisible ones. If nothing visible is left, tell the owner briefly and stop: no post.
5. Map each visible change to catalog entries (`gameright shot` listing). Aim for three to eight names.
6. Gaps: a visible shipped change with no catalog entry is reported to the owner as a gap. Never build shots or edit the catalog. Record around the gap.
7. Record the chosen names at both refs. Check the comparison output; no change means no post. If a name fails at the earlier ref because the feature is new, use the later clip alone.
8. Hero clip: pick the strongest change, cut a short clip with the media clip commands. Open on the new thing in the first second.
9. Draft: one hook line, one line naming the change, an optional question, a few tags. The draft stays a draft.
10. Approval: show the owner the clips, text and gap list. Post only after the owner's explicit yes. Media stays in `_logs/`, never committed.

Report: refs, visible changes and entries chosen, gaps, media paths, the post draft, or "no visible change".
