# The panel-book line: lettering, books, animatic, composite

Status: current plan
Read when: the panel-book data model and the three consumers that share it

The panel-book line (issue #379) is one data model with three consumers. `gameright.media.panelbook` holds the model — the manifest / lettering / dwells / pages loaders — and `panelbook_draw` its drawing primitives (font resolution, word wrap, text cards). The letterer, the book composer, and the animatic all load through that one model, so a panel means the same thing in every output the line produces.

## The lettering engine

`media letter` (piece 1) is the comic lettering engine: speech balloons with tails, radio boxes, caption boxes, and SFX, driven by a declarative lettering map over the shared model. The map declares what is said and how it is dressed; the engine's drawing primitives are the model's, shared with the composer.

## The book composer

`media book` (piece 2) composes a panels manifest plus a pages map into paginated page images (borders, gutters, page numbers), a PDF, and the shared data model written beside them — written in the shapes `media animatic` consumes. The book is not a terminal output: its by-product is the animatic's input, in the same model's form, so the line from panels to pages to motion has no translation step.

## The animatic

`media animatic` assembles panels plus a dwell map into holds under push-ins, page-turn flashes, a cue layout (sound-design anchors and span music windows), and a timeline manifest. It stands in the group's four-module seam shape: `animatic_plan` (inputs validated, the timeline laid out), `animatic_cues` (the cue sheet parsed, its anchors validated), `animatic_render` (the ffmpeg work), `animatic` (the command). Validation of the cue sheet's anchors happens at plan time, before any render — a cue pointing at nothing is a plan refusal, not a render surprise.

## The composite

`media composite` is panel composition as a pipeline of record: a locked master plate, keyed layers at their DD-record sizes, silhouette shadows, a shade-transfer polish — and verification against its own build record. It stands in the same four-module shape (`composite_plan`, `composite_stage`, `composite_check`, `composite`), and the check module is the design's point: the composite carries the record of how it was built, and the re-check judges the pixels against that record, so a composition is verified against its own declared construction rather than against a second opinion.
