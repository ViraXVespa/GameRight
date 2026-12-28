## The media group: `gameright media <animatic|audiocheck|book|capture-review-media|clip|composite|frames|freezescan|joincheck|letter|seqextract|sfx|about>`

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

Captions and labels use ffmpeg's `drawtext` filter. On an ffmpeg
build without it, such as Homebrew's default, the text is drawn
with Pillow and overlaid (issue #2365).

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

The clip ops are a library as well as a command. Every op is a
plain function in `gameright.media.clip` — `join`, `trim`,
`info`, and the rest of the op list under their own names — and
the segment joins live in `gameright.media.track` (`join`,
`join_each`). A build script imports them and calls them with
paths, in the shape the Video B builders needed and had to
re-implement as subprocess wrappers around another tool's CLI
(issue #386):

```python
from gameright.media.clip import join
join([Path("a.mp4"), Path("b.mp4")], 0.25, Path("joined.mp4"))
```

Inputs are `pathlib.Path`s, the output path comes back, and a
refusal raises `gameright.media.clip.ClipError` carrying the
same plain-words sentence the CLI would print. The command is a
dispatch over these functions, so the library call and the CLI
call are the same code path with the same verdicts.
