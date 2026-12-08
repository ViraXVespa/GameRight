# gameright-media — clip edits and placeholder SFX

Part of [GameRight](../README.md). The media group —
`gameright-media` (PyPI) — holds the non-generative media
utilities: ffmpeg clip edits and placeholder SFX synthesis.
(The generative half of the demo's old media pipeline is
DepthDriver's remit, not GameRight's.) Neither command fits a
phase group, so media is a small group of its own, registered
the same way as everything else.

## The media group: `gameright media clip` and `gameright media sfx`

The two halves of the demo's `media.py` that stay in the tools repo
(audit decision 13; the generative half is DepthDriver's). They fit
none of the five phase groups — clip edits are not evidence
production, sfx is not docs or shipping — so they form a small
`media` group of their own, registered the same way as everything
else.

`gameright media clip OP IN...` is the demo's ffmpeg wrapper: `info`,
`trim`, `join` (any xfade transition), `caption` (one caption or
timed `--cue`s), `sbs`, `export` (X / GIF / portrait, with the X
limits checked), `crop`, `zoom`, `fit`, `wipe`, `pip`, and `mark`.
Inputs are paths as given; `--root` places the default output folder
(`<root>/_logs/clip/`) and the `tools/data/movies.json` that named
`--box` regions read.

The compose layer sits on top of those primitives, in three modules
mirroring the demo's own layering (`gameright.media.promo` for the
promo styling, `gameright.media.track` for subject tracking and
segment joins, `gameright.media.compose` for the recipes): `punch`
(ease into a `--box`, hold,
ease back out), `callout` (a box or `--shape ring` outline plus a
promo chip label, optional `--leader` line, over `--start`/`--end`),
`montage` (clips joined with `--fade`, chip titles from `--labels`,
an optional `--end-card "TITLE|SUBLINE"`), `ba` (the before/after
recipe: it finds what changed, zooms in and slider-wipes a small or
subtle change, and goes side by side for a big one; `--layout`
forces a choice), and `spec` (a JSON edit list — punch / callout /
caption / hold / lower-third / ba / export steps, or a montage with
per-segment titles, trims, joins and callouts — run in order, paths
relative to the spec file). `wipe --style promo` (and `ba --style
promo`) is the promo comparison: chip labels with `--subs`, an eased
grip divider, one sweep, and a `.comparison.json` recipe sidecar
next to the output. The portrait fills `--fill track|focus|box` on
`fit`, `export`, `montage` and spec exports crop to the tracked or
callout region per segment before any chips are drawn. The demo's
`encode_seq` is not here — it belongs to the shot group's movie
port.

```
gameright media clip info clip.mp4
gameright media clip trim clip.mp4 --start 1.5 --end 6 --out short.mp4
gameright media clip sbs before.mp4 after.mp4 --out compare.mp4
gameright media clip ba before.mp4 after.mp4 --out ba.mp4
gameright media clip spec edit.json --out promo.mp4
```

`gameright media sfx` renders placeholder SFX wavs from a cue spec
(`tools/data/sfx-cues.json` in the target tree: sine/noise/mix/cat
synth graphs), byte-identical to the demo's output — the rendering
formulas are pinned by sha256 goldens in the tests, and `--check`
against the frozen demo passes all 21 of its cues. `--list`,
`--only`, `--prefix`, and `--dry-run` work the way the demo's did.

```
gameright media sfx --root ~/path/to/game-repo
gameright media sfx --check --root ~/path/to/game-repo
gameright media sfx --list --prefix p9_ --root ~/path/to/game-repo
```
