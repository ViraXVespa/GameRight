# `gameright shot bake`: declared bake steps

Part of [the shot group](../godot-shot.md).

The demo had four bake commands (camp, ground, frames, soles), each tied to
one game's art. `shot bake` generalizes them into a runner: a JSON config
declares the steps, and the runner knows nothing about what a step bakes.

`--config FILE` holds `steps`, a list. Each step declares `name`; `command`
(a list of arguments) or `script` (run with Python); optional `args`;
optional `group`; `inputs` (files that must exist first) and `outputs`
(files the step must produce).

- `shot bake --config FILE --list` lists the steps and runs nothing.
- `shot bake NAME --config FILE` runs one step.
- `shot bake --step-group GROUP --config FILE` runs that group's steps.
- `shot bake --all --config FILE` runs every step, in declared order.

A run stops at the first failing step. A step fails when it exits non-zero,
when an input is missing, when a declared output was not produced, or when
any file outside its declared outputs changed (`.git` and `_logs` aside).

Example config, with the demo's four bakes as step names only:

```json
{"steps": [
  {"name": "camp", "script": "tools/bake_camp.py", "group": "light", "outputs": ["assets/hub_light.png"]},
  {"name": "ground", "script": "tools/bake_ground.py", "group": "light", "outputs": ["assets/ground_wear.png"]},
  {"name": "frames", "command": ["python", "tools/bake_frames.py"], "outputs": ["assets/ui/frames/frame.png"]},
  {"name": "soles", "script": "tools/bake_soles.py", "outputs": ["data/actor_soles.json"]}
]}
```
