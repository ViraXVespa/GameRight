# Unused-sweep chunk
Skill: unused-chunk
Version: 2
Applies when: the owner or the cleanup plan names one disjoint chunk of paths for unused-code cleanup
Summary: Clean one unused-sweep chunk: type or teach the sweep first, delete only verified-unused code to a fixed point, commit per cause cluster, then stop.
Routes: local, cloud

One chunk is one closed path set. Work on the branch the owner names. Do not start the next chunk unless the owner asked for a sequential batch.

Rule: delete only what is cleanly verified completely unused. Uncertain, dynamic, string, hook, override or schema cases stay warnings. Most findings are unrecognized access patterns, not dead code: the default move is to add types or teach the sweep, and keep the code.

1. Baseline: right before this chunk, save the unused sweep over the chunk's paths to a baseline file outside the repo (`gameright prove unused`).
2. Type or teach: work the sites inside the chunk that would clear ambiguous rows, biggest first. Add real types in the chunk's own files with behaviour unchanged, or, when a whole class of access is genuinely live, teach the sweep with a selftest fixture showing a live case and a still-unused control. Never infer types from call sites. After a sweep change, read every newly deletable row before applying. No deletes on a typing pass.
3. Delete to a fixed point: apply only verified-dead deletions. Fix stale doc references in the same commit, keeping mentions of surviving definitions. Re-run after deletions until no new orphan appears. Never delete debug-only shipped code or a symbol a shot flow still calls by name.
4. Finish: run the chunk checks once, reading only RESULT lines (detail only on FAIL) (unused sweep, file cap, code map, load check, prove). Never write a placeholder review; paths that need a visual review get a real one.
5. Ship and stop: one commit per cause cluster (sweep teaching, typings, deletions); fetch before push; push plainly. Never push `main`; never merge.

Report: commits and pushed status, before and after counts, deletions and doc refs fixed, patterns taught or types added, kept rows with reasons, problems hit.
