# The media toolset

Status: current plan
Read when: the media toolset's design — the non-generative media utilities, their shape, and their seams
Code: `packages/gameright-media/` (code-map: `gameright-media`, `media clips`, `media audio`, `media books`, `media animatic`, `media review`)

`gameright-media` holds the non-generative media utilities: ffmpeg clip edits, frame sampling, placeholder SFX synthesis, the panel-book lettering and composition line, and the verify-side companions to all of it. It stands on gameright-core and registers its commands through core's federated `gameright.commands` entry point, exactly as a third-party toolset would.

## Core invariants

- **The non-generative half only.** The demo's old media pipeline divided by audit decision 13: the generative half is DepthDriver's remit, and what stands here makes and checks media from media that already exists — clips, panels, frames, placeholder audio. (GameRight's capture-side media work — capturing and packaging a game's own media — is the shot group's and this group's shared terrain; generation is not.)
- **Its own small group.** The media commands fit no phase group — clip edits are not evidence production, SFX is not docs or shipping — so media is a group of its own, registered the same way as everything else. The lint group later followed this precedent.
- **ffmpeg is the engine, declared as such.** Clip, frames, and the animatic's render stand on ffmpeg/ffprobe as external programs. The pure-Python halves (the correlation engine, the SFX synth, the lettering) stand on the standard library or the package's own code, and say so.
- **Modules split along their seams.** Each substantial command is a small pipeline of modules with one job each — plan (inputs validated, the work laid out), stage/render (the pixel or ffmpeg work), check (the re-check against the record), command (the thin surface). The animatic and the composite both stand in that four-module shape; the audiocheck in its two.
- **Cross-package reaches are lazy.** Nothing in the root distribution imports this package at load. The shot group's movie encode reaches media's clip module lazily, through shot's optional `movie` extra; inside the group, the same laziness keeps the heavy halves out of a light command's import path.

## The parts, and where they live

- **Clip and compose** — the ffmpeg wrapper's ops and the recipe layer standing on them. [media-clip.md](media-clip.md).
- **The panel-book line** — the shared data model, the lettering engine, the book composer, and the animatic that consumes the same model. [media-panel-books.md](media-panel-books.md).
- **The composite** — panel composition as a pipeline of record, in the panel-books sibling: a locked master plate, keyed layers at their recorded sizes, silhouette shadows, a shade-transfer polish, verified against its own build record.
- **The verification group** — the verify-side companions: sequential frame extraction, join checking, freeze scanning, the audio sync verifier, and the standing visual-review capture. [media-verification.md](media-verification.md).
- **Frames and SFX** — `media frames` samples stills from a clip by position (head/mid/tail by default, or named percents, times, and frame indices), one PNG and one manifest line per position. `media sfx` renders placeholder SFX wavs from a cue spec (sine/noise/mix/cat synth graphs), byte-pinned to the demo's goldens, stdlib-only — a placeholder is a stand-in with a known shape, and its bytes are pinned so a stand-in never silently changes character.

## Jobs

| Job | Open |
|---|---|
| Clip ops and the compose layer | [media-clip.md](media-clip.md) |
| The panel-book line: lettering, books, animatic, composite | [media-panel-books.md](media-panel-books.md) |
| The verification group and the audio check | [media-verification.md](media-verification.md) |
