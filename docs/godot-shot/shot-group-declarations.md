The two declarations above, as the demo itself would write them.
`tools/data/bakes.json` — the demo's two bake pairs:

```json
{"pairs": [
  {"png": "assets/baked/hub_light.png",
   "source": "scripts/graphics/light_rt/hub_bake.gd",
   "stamp": "HUB_BAKE_STAMP"},
  {"png": "assets/baked/ground_wear.png",
   "source": "scripts/graphics/ground_shader.gd",
   "stamp": "GROUND_WEAR_STAMP"}
]}
```

`tools/data/scenes.json` — the demo's six scenes; `hub` carries a
`flag` because the demo's driver poses it under its camp flag,
and `capture` with no `--scene` shoots the first declared scene:

```json
{"scenes": [
  {"name": "dungeon"},
  {"name": "camp"},
  {"name": "hub", "flag": "camp"},
  {"name": "title"},
  {"name": "splash"},
  {"name": "fs_gate"}
]}
```
