# gameright-media

The media toolset of [GameRight](../../README.md): the gameplay-video
and placeholder-audio commands, extracted from the original `wdbtools`
package (GameRight reorganization, step 4). It stands on
[gameright-core](../gameright-core) and registers its commands through
core's federated `gameright.commands` entry point, exactly as a
third-party toolset would; installing only gameright-core yields a
working CLI without this group.

- `gameright.media.animatic` — `gameright media animatic`: the
  animatic assembler (panels + dwell map → holds under push-ins,
  page-turn flashes, a cue layout — sound-design anchors and
  span music windows — and a timeline manifest), in four modules
  along its seams: `animatic_plan` (inputs validated, the
  timeline laid out), `animatic_cues` (the cue sheet parsed, its
  anchors validated), `animatic_render` (the ffmpeg work),
  `animatic` (the command).
- `gameright.media.audiocheck` — `gameright media audiocheck`: the
  sync-coincidence verifier (template cross-correlation offset,
  attack-peak frame, RMS continuity, closing fade) over a delivered
  file and its source, in two modules along its seam:
  `audiocheck_corr` (the pure-Python FFT correlation engine),
  `audiocheck` (the command). It writes nothing.
- `gameright.media.book` — `gameright media book`: the panel-book
  composer (issue #379, piece 2): a panels manifest + pages map →
  paginated page images (borders, gutters, page numbers), a PDF,
  and the shared data model written beside them in the shapes
  `media animatic` consumes.
- `gameright.media.clip` — `gameright media clip`: ffmpeg clip edits
  (info, trim, crossfade join, caption, side-by-side, X/GIF export,
  crop, zoom, fit, wipe, pip, mark), built on ffmpeg/ffprobe. Its
  ops are also importable functions (`join`, `trim`, `info`, …)
  taking paths and returning the output path, with refusals raised
  as `ClipError` — a build script calls them directly instead of
  shelling out to the CLI (see docs/media.md).
- `gameright.media.compose` — the compose layer of `media clip`
  (ba, punch, callout, montage, spec), standing on clip/promo/track.
- `gameright.media.composite` — `gameright media composite`: panel
  composition as a pipeline of record (locked master plate, keyed
  layers at their DD-record sizes, silhouette shadows, a
  shade-transfer polish), verified against its own build record,
  in four modules along its seams: `composite_plan` (the spec and
  the records validated), `composite_stage` (the pixel work),
  `composite_check` (the re-check), `composite` (the command).
- `gameright.media.frames` — `gameright media frames`: still frames
  sampled from a clip by position (head/mid/tail by default, or
  named percents, times and frame indices), one PNG and one
  manifest line per position, built on ffmpeg/ffprobe.
- `gameright.media.lettering` — `gameright media letter`: the comic
  lettering engine (issue #379, piece 1): speech balloons with
  tails, radio boxes, caption boxes and sfx, driven by a
  declarative lettering map over the shared panel-book model.
- `gameright.media.panelbook` — the panel-book data model (issue
  #379): the manifest / lettering / dwells / pages loaders the
  letterer, the composer and the animatic share.
  `gameright.media.panelbook_draw` holds its drawing primitives
  (font resolution, word wrap, text cards).
- The verification group (issue #385) — the verify-side companions
  to the group's output, registered from `definitions_verify`:
  `gameright.media.seqframes` (the sequential-decode frame engine:
  it decodes the stream and counts the frames itself, so it stays
  honest where ffmpeg's frame-counting filters restart their count
  on a mid-stream parameter change), `gameright.media.seqextract`
  — `gameright media seqextract`: named frames extracted by that
  count; `gameright.media.joincheck` — `gameright media joincheck`:
  a joined file verified against its source segments (sequential
  counts, boundary classification, the exit-frame contract; writes
  nothing); `gameright.media.freezescan` — `gameright media
  freezescan`: per-clip freeze statistics from freezedetect, with
  optional verdict limits (writes nothing).
- `gameright.media.promo` — the promo styling of wipe/ba (chip
  labels, eased grip divider, end cards).
- `gameright.media.track` — portrait subject-tracking fills
  (`--fill track|focus|box`) and segment joins.
- `gameright.media.sfx` — `gameright media sfx`: placeholder SFX wavs
  rendered from a cue spec (sine/noise/mix/cat synth graphs),
  byte-pinned to the demo's goldens; stdlib-only.

The root distribution's shot group drives `gameright.media.clip`
lazily for its movie encode/readback; nothing else in the root
distribution imports this package.
