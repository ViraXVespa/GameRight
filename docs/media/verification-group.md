## The verification group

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
