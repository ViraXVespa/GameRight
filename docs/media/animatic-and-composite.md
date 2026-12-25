## Animatics and composites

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
