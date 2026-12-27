# The verification group and the audio check

Status: current plan
Read when: media's verify-side design — proving things about media files instead of making them

The verification group (issue #385) is the verify-side family the video productions hand-rolled per film: commands that prove things about media files instead of making them. The group's verifiers write nothing — `joincheck`, `freezescan`, and `audiocheck` are read-only by design, and `seqextract` writes only the frames it was asked to extract.

## One honest counting engine

The group shares one engine, `gameright.media.seqframes`, which decodes a video stream to raw frames through a pipe and counts the frames itself as they pass. That count is the point: ffmpeg's frame-counting filters keep their count in the filter graph, and the graph restarts it where a joined file changes stream parameters mid-stream — on a constructed join, `select='eq(n,5)'` fires twice, `select='eq(n,25)'` never fires, and `trim=end_frame=25` passes all 40 frames. The standing rule the productions learned — never frame-count-filter a joined file — is the one this engine makes structural: where a count decides a verdict, the count is taken by decoding, not trusted from a filter.

## The commands

- **`media seqextract CLIP --at f40`** — named frames extracted by the sequential count: the honest counterpart of `media frames` for joined and assembled files. Positions are frame indices only — head/mid/tail are positions in a count this command refuses to take on trust, so it does not offer them. A named frame the stream does not hold fails the run in plain words with nothing written: existence is proven by the decode itself.
- **`media joincheck JOINED SEGMENT...`** — a joined file verified against the segments its assembly claims, in assembly order: the joined file must hold exactly the segments' frames in sum, counted sequentially on both sides. At each boundary the two frames either side are diffed against the source frames they claim to be, each within `--tol` — a frame matching neither side is a blend or a foreign frame, a frame matching the other side sits on the wrong side of the boundary, and where the two sides are too alike to tell apart the boundary fails as **unverifiable** rather than passing unexamined. The exit frame is held to its own `--exit-tol`. A check that cannot tell does not guess.
- **`media freezescan`** — per-clip freeze statistics from freezedetect, with optional verdict limits.
- **The standing visual-review capture** (`capturereview` / `captureshoot`) — the review-side capture that stages what a reviewer is to look at, in the group's record form.

## The audio check

`media audiocheck` is the sync-coincidence verifier over a delivered file and its source: template cross-correlation offset, attack-peak frame, RMS continuity, closing fade. It stands in two modules along its seam — `audiocheck_corr`, the pure-Python FFT correlation engine, and `audiocheck`, the command — and it writes nothing. The correlation is the package's own engine, not an ffmpeg filter's report, for the same reason seqframes counts for itself: the verdict is only as honest as the measurement it stands on.
