# gameright-media — clip edits, frame sampling, an audio sync verifier, the verification group, the animatic assembler, the panel-book lettering engine and composer, panel composition, the standing visual-review capture, and placeholder SFX

Part of [GameRight](../README.md). The media group —
`gameright-media` (PyPI) — holds the non-generative media
utilities: ffmpeg clip edits, frame sampling and placeholder SFX synthesis.
(The generative half of the demo's old media pipeline is
DepthDriver's remit, not GameRight's.) Neither command fits a
phase group, so media is a small group of its own, registered
the same way as everything else.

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

`gameright media frames CLIP` samples still frames from a clip by
position — the verification stills the video productions used to
pull with ad-hoc ffmpeg one-liners (issue #380). With no `--at` it
takes the named trio: the head (first frame), the mid (middle
frame) and the tail (last frame). Each `--at` names one more
position, in four shapes: `head` / `mid` / `tail`, a percent
through the clip (`25%`, `12.5%`), a time in seconds (`12.5s`), or
a frame index (`f40`, 0-based). Every position is resolved against
the probed frame count before anything is written — a position the
clip does not have (a percent past 100, a time past the end, a
frame index beyond the last frame) refuses in plain words with
nothing written. Frames are extracted by exact frame number, and
each lands as `<clip stem>-<label>.png` in the output folder
(`--out`, default `<root>/_logs/frames`) with one manifest line in
the result per frame: the source, the frame index, the timestamp
and the path. Which positions a check needs, and what to look for
in them, is protocol, not code — the stills feed a reviewer (a
human, or `gameright shot review`) unchanged. When the check is a
number rather than an eyeball — did this render actually change,
and over how much of the frame — the stills go to
`gameright shot diff before.png after.png --max-ratio 0.02`: a
per-pixel comparison of two PNGs (or two folders paired by file
name) with a `--tol` per-channel tolerance, a failure threshold
on the changed fraction, and optional `--mask` rectangles and
`--out` diff images. It sits in the shot group and is documented
with it ([godot-shot.md](godot-shot.md)), but it is the differ
for composition stills too; a producer mid-composition reaches
for it instead of hand-rolling a PNG differ (issue #386).

```
gameright media frames trailer.mp4
gameright media frames trailer.mp4 --at 25% --at 12.5s --at f40 --out stills/
```

`gameright media audiocheck DELIVERED SOURCE` proves a delivered
file's audio sits where its picture says it must — the check the
Video B production ran by hand against its finals, because a
build's intention is not evidence about the file that went out
(issue #384). `--window START,END` cuts the template out of the
source audio between those seconds; the command decodes both
files and searches the delivered audio around the expected
position (`--expect`, defaulting to the window's own start;
`--search` is the search's half-width in seconds) by locally
normalised cross-correlation — each candidate start scored
against the energy of the window it would cover, so 1.0 is an
exact match whatever the loudness. The offset verdict reports
the measured offset in milliseconds with the correlation's
strength, and passes inside `--tolerance` ms (default 10) at a
correlation at or above `--min-ncc` (default 0.80); below that
floor the verdict is that there is no match to measure.
`--peak START,END` names the delivered window whose loudest
sample is the attack, and `--frame N` (at `--fps`, default 30)
asks whether that sample lands in frame N — the
strike-coincidence question, asked of the delivered file. The
continuity verdict prints RMS windows across the file and
fails on a silent interior window in an otherwise loud file
(a dropout); `--fade START` asks the closing fade's RMS to
fall from that second to the end. Every verdict is plain words
with the measured numbers in it, and the command writes
nothing — the MCP ACCESS table classes it as a read. The
correlation engine is a pure-Python FFT (the media toolset
carries no numeric dependency); the search width is what the
search costs, so it is an argument rather than a constant.

```
gameright media audiocheck final.mp4 bitter.wav --window 3.20,4.10 --peak 3.40,3.52 --frame 103
gameright media audiocheck final.mp4 bitter.wav --window 3.20,4.10 --expect 30.00 --fade 222.0
```

The verification group (issue #385) is the verify-side family
the video productions hand-rolled per film: three commands
that prove things about media files instead of making them.
They share one engine, `gameright.media.seqframes`, which
decodes a video stream to raw frames through a pipe and
counts the frames itself as they pass. That count is the
point: ffmpeg's frame-counting filters keep their count in
the filter graph, and the graph restarts it where a joined
file changes stream parameters mid-stream — on a constructed
join whose second segment changes resolution,
`select='eq(n,5)'` fires twice (once per segment),
`select='eq(n,25)'` never fires, and `trim=end_frame=25`
passes all 40 frames. (The production's version of the same
lesson: `trim=end_frame=111` passed 220 frames on final-v3;
the standing rule it taught — never frame-count-filter a
joined file — is the one this engine makes structural.)

`gameright media seqextract CLIP --at f40` extracts named
frames by that sequential count — the honest counterpart of
`media frames` for joined and assembled files. Positions are
frame indices only (`f40` or `40`, 0-based, repeatable):
head/mid/tail are positions in a count this command refuses
to take on trust, so it does not offer them. A named frame
the stream does not hold fails the run in plain words with
nothing written — existence is proven by the decode itself.
Found frames land as `<clip stem>-f<index>.png` in `--out`
(default `<root>/_logs/seqextract`), one manifest line per
frame.

`gameright media joincheck JOINED SEGMENT...` verifies a
joined file against the segments its assembly claims, in
assembly order. The frame counts are sequential on both
sides: the joined file must hold exactly the segments'
frames in sum. At each boundary, the two frames either side
are diffed against the source frames they claim to be: each
must match its own side within `--tol` (a mean per-channel
difference, default 3) — a frame matching neither side is a
blend or a foreign frame, a frame matching the other side
sits on the wrong side of the boundary, and where the two
sides are too alike to tell apart the boundary fails as
unverifiable rather than passing unexamined. The exit frame
— the joined file's last frame against the last segment's —
is held to `--exit-tol`, a max channel difference whose
default is 0, the production's byte contract. The command
writes nothing. This is the check that caught the defective
first v3-swap file's corrupted body segment; the joiner had
not.

`gameright media freezescan CLIP...` is the first-pass
motion check: ffmpeg's freezedetect (`--noise`, default
-55 dB; `--min-dur`, default 0.4 s) rendered as per-clip
statistics — the freeze runs, the frozen total, the worst
run — with the same numbers in the result fields.
`--max-worst` and `--max-total` turn the report into a
verdict per clip. It writes nothing. `shot campaign`'s
verify step still probes with `clip info` alone; consuming
this scan there is follow-on work (issue #458).

```
gameright media seqextract final.mp4 --at f111 --at f2500 --out stills/
gameright media joincheck final.mp4 seg-head.mp4 seg-body.mp4 seg-tail.mp4
gameright media freezescan clips/*.mp4 --max-worst 2.5
```

`gameright media capture-review-media --build <head>` is the
standing visual-review capture (issue #641): every HTML page
under the build tree (`--root`), photographed full-page at
both widths — wide 1440x900 and narrow 390x844, the house's
witness pair (`--widths` also takes either alone) — in a
headless browser over a local serving of the tree, and filed
as one set per build head under `--out` (default
`<root>/_logs/capture-review-media`): `<page>--<width>.png`
per page and width, each stamped with the head in its PNG
text metadata, plus the set's `manifest.json`. The head is
verified where it can be: when the build tree is a git
checkout, a head given as a sha must match the tree's HEAD,
and a state name the tree cannot verify is recorded in the
manifest as caller-declared. A run stages its set and swaps
it in only when complete, so re-running per head produces a
fresh, complete set and a failed run leaves the last good
set untouched. The engine is Playwright (declared in the
media deps, not required); without it the command refuses
in plain words and writes nothing. It is artefact-generic —
any build whose pages go up for visual review — with the
theoviralogy build's media-by-lot step as its first
consumer.

```
gameright media capture-review-media --build b8cab19 --root ../theoviralogy-pub --out review/
```

**Convention — the caps-file text-source pattern.** Caption
wording lives in files, never as string literals inside an
edit definition. Each scene carries a `caps/` directory
holding one plain-text file per caption line (`c04.txt`,
`c08a.txt`, `c_truck.txt`); a file's whole content is the
line verbatim, speaker prefix included (`TRUCKERCHAN: …`,
`TRUCK-KUN: …`, `VESWION (RADIO): …`). The edit script
names the file and hands it to the renderer as the text
source — the Video A scripts passed
`textfile=caps/<name>.txt` to ffmpeg's drawtext — so timing
and placement live in the script while wording lives in the
caps files, where it can be edited, reviewed, and re-read by
every later builder without touching the edit graph. This
is the text-source discipline behind the media group's
caption and spec work; name it and reach for it instead of
re-inventing per-scene strings. (Evidence: Video A's v1 film
production, `prod-scene*/edit-s*.py` and `poc-scene1/edit*.py`
over their scenes' `caps/` directories, 2026-12.)

`gameright media animatic` assembles an animatic from still
panels — the generalisation of the Video A novel build's film
stage, and piece 3 of the panel-book package (issue #379). Its
inputs are data: a panels manifest (`{panel_id: image}` — the
novel's FINAL-MANIFEST shape — or an ordered list of image paths
/ `{id, file}` objects) and a dwell map (`{panel_id: seconds}`),
plus an optional pages map (`{panel_id: page}`) and an optional
sound-design cue sheet. Each panel is held for its dwell under a
slow push-in (`--zoom`, default 1.07), panels cut hard to each
other, and a white gutter-flash (`--flash`, default 0.13s)
stands where the pages map says the page turns. The cue sheet
lays audio over the silence two ways: sound-design cues placed
at panel or film-time anchors, and a span cue — the music
window — laid under a named span of panels (`span: [first,
last]`, the window computed from the laid-out timeline), each
kind carrying per-cue gain and fades at its edges. Beside the
film it writes a timeline manifest (per panel: file, dwell,
film start/end; per cue: anchor — a span cue's record names the
span it covered — and placed or unplaced-with-reason). Refusals are plain words before
any rendering; a cue whose file is missing is named unplaced in
the manifest and the result, and the result is a FAIL because
the delivered film is not the specified one.

```
gameright media animatic panels/FINAL-MANIFEST.json DWELLS.json --pages PAGES.json --cues cues.json --out animatic.mp4
```

**Convention — the batch manifest discipline.** Panels are
generated in batches, and each batch keeps one manifest as
its file of record (in Video A's novel production,
`novel/panels/MANIFEST-A.md`, `-B`, and `-C`, one per worker
batch). The manifest's header names the batch and its style
anchor of record; its table carries one row per panel —
panel, page or beat, the file of record, and a per-panel
verdict with what was checked — and a defect log closes it.
Only the file listed for a panel is that panel; superseded
attempts are named in the log under a do-not-use heading,
with the defect or the reason recorded beside each. When
the anchor changes mid-batch, the change is logged in the
manifest header, the affected panels are regenerated
against the new anchor, and their earlier files move to the
superseded list; a later correction is appended as a dated
entry naming the new file of record, never edited in
silently. It is DepthDriver's store/prove discipline
applied to panel work — one file of record, verdicts beside
the work, nothing silently replaced — and a panels manifest
handed to `media animatic` should be the product of a
manifest kept this way, so the film stage never has to
guess which attempt is current. (Evidence: Video A's novel
panel batches, 2026-12.)

`gameright media composite SPEC` composes a panel — the Video A
novel build's composition method, generalised (issue #387, the
panel-book package's composition stage alongside the animatic).
Its input is data: a composition spec naming one locked master
plate per setting (environment only, approved once, never
re-rolled per panel), an optional crop and scale that frame the
canvas from it, and the subject layers in order. Every layer is
keyed (its own alpha when it carries one, else the production's
green key) and staged at its size of record: a layer naming a
DepthDriver subject document (`dd.export/1`) takes its staged
height from the record's `draw_scale`; a record declaring
`"exempt"` leaves the size to the scene, and the spec names the
height; a layer with no record names its height in the spec. A
size never comes from the frame it lands in, and a spec height
beside a numeric `draw_scale` refuses — one source per size.
Placement is canvas data too (`x`, `ground`, and `contact`, the
share of the layer standing above its ground line). Cast shadows
are projected from the layers' own silhouettes onto the plate
before the subjects land — sheared and squashed along the spec's
sun — so they are aligned by construction and invent nothing.
The polish is a distinct final stage that never re-composes:
name a polished redraw as the spec's `polish` and only its light
transfers (the shade transfer: the flat multiplied by the
polished frame's smoothed luminance ratio, clipped), so the
polish's geometry can never enter the frame. The build writes
the flat, the final, a masks canvas carrying each layer's
footprint, and a build record (`<stem>.composite.json`: canvas,
per-layer sizes with their sources, footprints, and the plate's
and flat's sha256), and the delivered frame is verified against
that record before the result may PASS: each subject's contrast
against the plate must survive over its footprint, at its record
place and size, and the plate outside the subjects must match
the flat under a smooth-light model — a missing or shifted
subject, or content the polish invented on the plate, fails with
the measured numbers. `RECORD --verify FINAL` re-runs that
re-check standalone against any finished frame (the standing
answer to an external polish pass), writing nothing; it first
hash-checks the plate and flat on disk against the record, so a
plate swapped after the build fails as not the plate of record.
Refusals are plain words before anything is written.

```
gameright media composite panel-02.json
gameright media composite panel-02.composite.json --verify panel-02-polished.png
```

The panel-book package (issue #379) is three faces over one
shared data model: a book is four JSON files keyed by panel id
— a panels manifest, a lettering map, a dwell map and a pages
map — and each face reads and writes the model's files, so the
faces compose in any order. The manifest is the animatic's
strict shape (`{panel_id: image}` or an ordered list), extended
at the model's edge with text-card entries (`{"card": words}`):
the letterer and the composer materialise a card into an image
file and write the strict shape back out, so what reaches
`media animatic` is always the shape it already consumes.

`gameright media letter` is the lettering engine (piece 1): a
panels manifest and a lettering map in, lettered panels and
the manifest that names them out. Each lettering item is
`{text, kind, pos}` in panel pixels, with optional `size`,
`maxw`, `tail` and `fit`: `speech` draws a rounded balloon with
a tail (to the item's `tail` tip, or below the box by default),
`radio` a double-border box in italic, `caption` a plain box,
and `sfx` bare stroked text. Text wraps greedily and the box
sizes to the wrapped text; a `fit: [w, h]` item shrinks its
type until the box fits inside the box given — the shrink-to-fit
a hand letterer applies to a sign or a fixed band, carried in
the data. Fonts are files (`--font`, `--font-italic`), never
fontconfig. Panels the map does not name pass through
unlettered. Refusals are plain words before anything is
written; the lettered panels render into a staging folder and
move into place only when every panel has rendered.

```
gameright media letter panels/manifest.json LETTERING.json --out-dir lettered/
```

`gameright media book` is the panel-book composer (piece 2): a
panels manifest and a pages map in, paginated page images and
a PDF out — and, written into the same folder, the data model
itself (`manifest.json` naming every panel image by absolute
path, `pages.json`, and `dwells.json` when `--dwells` is
given), so the folder is a complete animatic input set. Panels
stack down each page at the page width (`--page-width`,
default 1280) between margins and gutters, each framed with a
black border, the page number centred in the footer; a card
entry renders as a full-width text card. Every panel must
carry a page and the map must name only manifest panels —
both refuse in plain words before anything is written.

```
gameright media book lettered/manifest.json PAGES.json --dwells DWELLS.json --out-dir book/
gameright media animatic book/manifest.json book/dwells.json --pages book/pages.json --out film.mp4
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

## Pushing a media repo: the slice-push procedure

Media work piles up in git fast, and past a few gigabytes a
push stops being a push. This note is the procedure for that
wall — a procedure, not a tool: two commands and a worktree
discipline, whose value is judgement — when a push needs
slicing, how the replay is verified — not mechanism. It
was proved on the
isekai-time repo on 2026-12-11, landing a ~5.3 GB media
history on GitHub (final push `7e6220c..8f58d87`).

**The failure it answers.** A push whose new objects total
several gigabytes dies mid-transfer — `send-pack: unexpected
disconnect while reading sideband packet`, the remote end
hung up — on isekai-time after ~41 minutes. No single file
needs to break GitHub's 100 MB per-file limit (the largest
file in that history was 56.5 MB); the aggregate pack is the
wall. Tuning does not save it: a retry over HTTP/1.1 with a
2 GB `http.postBuffer` died the same way after ~21 minutes.
Git LFS is not the answer at this size either (1 GB free
quota). Nothing is lost when a push dies this way: every
commit is still safe locally.

**Precondition.** The oversized history must be unpublished
— local-only commits nobody else has based work on. Slicing
rewrites those commits' granularity — content and final
tree unchanged — so it is only available before the history
first reaches the remote. A stack that is already pushed
needs a different conversation.

**The procedure.**

1. Make a side worktree at the parent of the unpublished
   stack: `git worktree add <side-dir> <parent-commit>`. The
   main checkout is not touched until the end.
2. In the worktree, re-commit the stack's content as a
   series of slice commits, each under ~1 GB, grouped by
   directory. The isekai-time run: a first small slice for
   the `.gitignore` change, then `harvest/x-media-files`
   in 3 slices, then
   `depthdriver/sources/video` in 10 slices batched by
   directory. Push each slice as it lands; never run two
   pushes at once.
3. Cherry-pick the ordinary commits that sat on top of the
   re-sliced commit onto the slice tip, in order, still in
   the worktree (46 commits in the proved run).
4. **Verify before pushing the replay:** the tree at the
   cherry-picked tip must be identical to the local branch's
   HEAD tree — compare `git rev-parse <tip>^{tree}` with
   `git rev-parse HEAD^{tree}` in the main checkout. Equal
   tree hashes are the whole proof: the replayed history
   delivers exactly the original stack's content. If they
   differ, stop: do not push, and do not repoint anything.
5. Push the cherry-picked stack from the worktree.
6. Repoint the local branch to the pushed tip with
   `git reset --keep`. The `--keep` is the point: the branch
   moves without touching working-tree files, so uncommitted
   work in the main checkout (on isekai-time: a database,
   generation bookkeeping) survives untouched, uncommitted.
7. Verify the end state — local `main` equals `origin/main`
   — then remove the side worktree and any slice scripts.

**The standing lesson.** Commit media in slices under
~1 GB as you go. This procedure is the rescue for a history
that has already accumulated; a repo that lands its media
in small commits never needs it.
