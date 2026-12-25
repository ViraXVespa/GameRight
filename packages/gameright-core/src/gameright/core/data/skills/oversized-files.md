# Handling an oversized file
Skill: oversized-files
Version: 4
Applies when: a file-cap check names a file over the size floor its project declares, or a size sweep is chartered
Summary: Bring an over-cap file under its floor by moving whole functions behind a facade — no behaviour change, proved before and after.
Routes: local, cloud, web

Address: this work stands at `prove.static-checks` — resolve it with `gameright look route --job prove.static-checks` and read the manual it names; a Godot tree's script half stands at `godot.script-cap`.

A file is oversized only against the cap its own project declares: read the cap from the project's declaration (where its file-cap check reads it), never from this skill. Worked example: the demo project declares a 10,000-byte ship floor — a file at or over it fails — and a 5,000-byte sweep target for chartered sweeps. Your project's numbers are its own.

1. Inventory first. Run the project's own cap check (`gameright prove file-cap`; a Godot tree adds `gameright prove script-cap`) and take the ranked list it prints. Never split a file the check did not name; never estimate sizes by eye.
2. Baseline. Run the project's own check suite (its prove umbrella, its tests) and keep the output. The split is proved against this baseline.
3. Plan whole-function moves. Private helpers move together with the constants and state they own, into sibling helper files. Public functions and shared constants stay in the original file — the facade — so every caller works unchanged. Where the language needs it, moved functions take the facade's state as a parameter and the facade keeps one-line delegates under the original names.
4. A single function over the target stays whole. If one function alone exceeds the sweep target, leave it in place and name it in your report. Never carve a function mid-body to hit a number.
5. Move, don't rewrite. No features, no renames, no reformatting, no drive-by cleanups. The only new code is the wiring a move needs: a delegate line, an import, a load path.
6. Prove. Re-run the cap check — the file stands under its floor — and the check suite: no new findings against the baseline. Account for the moved code in substance: every function that left stands in a helper, unchanged.
7. Report. Every file cut: path, bytes before and after. What still stands over the floor or target, named — including any function left whole under step 4.

Not a defect: a file under its floor is not split for cleanliness, and outside a chartered sweep a file in the sweep band is left alone. Never split to satisfy a number the project has not declared.

Size sweeps for the Bot: read only this skill, the bot-constitution skill and the project's refactor rules. Files left over a floor by builders are expected input, not a missed split. Split files over the floor first; one size PR may batch the sweep band too.
