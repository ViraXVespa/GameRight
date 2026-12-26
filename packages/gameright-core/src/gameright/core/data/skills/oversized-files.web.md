# Handling an oversized file — the web form
Skill: oversized-files
Version: 3
Applies when: a file-cap check names a file over the size floor its project declares, or a size sweep is chartered
Summary: Bring an over-cap file under its floor by emitting the split as artefacts — the inventory, the plan, and every resulting file whole — for a code-capable hand to apply.
Routes: web

Address: this work stands at `prove.static-checks` — resolve it with `gameright look route --job prove.static-checks` and read the manual it names only on FAIL or for a flag; a Godot tree's script half stands at `godot.script-cap`.

You cannot run a command or touch a file. Everything you work from is pasted to you, and everything you produce is an artefact a host or a code-capable agent applies verbatim. Work only from what is pasted; name anything else you need and stop until it arrives — a plan over a file you have not seen is a guess wearing a plan's clothes.

1. Get the inventory. Ask the host to run the project's own cap check (`gameright prove file-cap`; a Godot tree adds `gameright prove script-cap`) and paste its output, with the cap the project declares (where its file-cap check reads it; the worked example declares a 10,000-byte ship floor and a 5,000-byte sweep target). Never split a file the pasted check did not name; never estimate sizes by eye.
2. Get the baseline. Ask for the project's check suite (its prove umbrella, its tests) run before any change, pasted, RESULT lines first and detail only on a FAIL. The split is proved against this baseline.
3. Get the bodies. Ask for the full text of each named file, pasted whole, and the project's own words on how its files are checked. A file whose text you do not hold stays out of the plan.
4. Emit the split plan. Whole-function moves only: private helpers move together with the constants and state they own, into sibling helper files; public functions and shared constants stay in the original file — the facade — so every caller works unchanged; where the language needs it, moved functions take the facade's state as a parameter and the facade keeps one-line delegates under the original names. A single function over the sweep target stays whole — name it in the plan as left whole. Never carve a function mid-body to hit a number.
5. Emit every resulting file whole: the facade and each helper, complete final contents, one artefact per file, each labelled with its path. Move, don't rewrite — no features, no renames, no reformatting; the only new code is the wiring a move needs: a delegate line, an import, a load path. A partial file is a failed artefact: if you cannot emit one whole, say so and stop.
6. Close with the application order and the proof owed back: the host applies the artefacts in the order emitted, then pastes the cap check and the check suite re-run. Read the pasted results against the baseline — the named files under the floor, no new findings. A pasted pass is gates pass, not proved: say what the pasted output shows, and what it cannot show.
7. Report. Every file cut: path, bytes before and after — count the artefacts you emitted. What still stands over the floor or target, named, including any function left whole under step 4.

Not a defect: a file under its floor is not split for cleanliness, and outside a chartered sweep a file in the sweep band is left alone. Never split to satisfy a number the project has not declared.
