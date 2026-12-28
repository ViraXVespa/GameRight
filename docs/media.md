# gameright-media — clip edits, frame sampling, an audio sync verifier, the verification group, the animatic assembler, the panel-book lettering engine and composer, panel composition, the standing visual-review capture, and placeholder SFX

Status: current
Read when: clip edits or placeholder sound effects

Part of [GameRight](../README.md). The media group —
`gameright-media` (PyPI) — holds the non-generative media
utilities: ffmpeg clip edits, frame sampling and placeholder SFX synthesis.
(The generative half of the demo's old media pipeline is
DepthDriver's remit, not GameRight's.) Neither command fits a
phase group, so media is a small group of its own, registered
the same way as everything else.

| Job | Open |
| --- | --- |
| The media group: clip ops and the compose layer | [clip-ops.md](media/clip-ops.md) |
| media frames and media audiocheck | [frames-and-audiocheck.md](media/frames-and-audiocheck.md) |
| The verification group: seqextract, joincheck, freezescan and capture-review-media | [verification-group.md](media/verification-group.md) |
| media animatic and media composite | [animatic-and-composite.md](media/animatic-and-composite.md) |
| The panel-book package: letter, book, and placeholder sfx | [panel-books-and-sfx.md](media/panel-books-and-sfx.md) |
| Pushing a media repo: the slice-push procedure | [slice-push.md](media/slice-push.md) |
