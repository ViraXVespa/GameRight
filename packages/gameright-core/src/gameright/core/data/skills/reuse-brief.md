# Staged reuse brief
Skill: reuse-brief
Version: 2
Applies when: the owner names a slice of the staged reuse brief to implement
Summary: Implement the owner-named items of the staged reuse brief as shared same-shape helpers, clear the completed items on the same PR, then stop.
Routes: local, cloud

The brief file is the project's staged reuse brief (the path its status command or declaration names). Do not invent brief rows or optimization items. Do not start size, extract, relocate, docs or optimization flows unless the owner names that flow. No new frameworks or behaviour changes.

1. Status first: run `gameright status bot-status` and read the printed brief.
2. Read set: the brief body, one code-map row for the cluster, only the files the named items touch. To find candidates for an owner-named sweep, `gameright prove dupes`.
3. Implement same-shape helpers for the named slice: shared helpers called from the call sites, small and static where possible. New helper files go beside the facade that owns them. Move whole functions with `gameright lint split` when a touched file must split. Keep touched files under the floor the project declares.
4. Docs: update the code-map row when a new public helper path appears.
5. Clear completed brief items on the same PR: remove only the items this PR finished; leave the brief's how-to headers untouched; an emptied brief keeps its heading. No second PR for this edit.
6. Prove: the Bot prove list, once after the batch of edits; read only RESULT lines, detail only on FAIL. For hot paths and shared helpers, capture output before the edit, rerun after, and diff; revert any item you cannot show identical and report it. Tools: feed the same inputs through old and new code and compare the bytes.
7. Ship and stop: commit including the brief clear, push plainly, one PR. Never push `main`; never merge.

Report: PR URL, brief items done and cleared, paths touched, verdicts, remaining brief items.
