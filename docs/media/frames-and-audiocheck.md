## Frame sampling and the audio sync check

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
with it ([godot-shot.md](../godot-shot.md)), but it is the differ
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
