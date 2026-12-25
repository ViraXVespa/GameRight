## `gameright prove script-cap`

```
gameright prove script-cap --root ~/path/to/game-repo
```

`script-cap` — duplicate `.gd` basenames (any casing), stray `.gd`
files outside the tree's code roots, and the size cap (`--limit`
bytes, default 10000). Under the cap sits the sweep band (issue
#278, the demo's second tier): a script at or over half the cap
and under it is listed as a `BAND` row — working pressure for a
size sweep, never a failure. The roots are `scripts/` and `tools/data/`
by default (so `tools/` and `addons/` are legitimate homes), or the
top-level `code_roots` list the tree declares in
`design/routes.yaml` — a project whose code lives in `src/` declares
`code_roots: [src]` and is judged against its real tree. A tree
whose fixture scripts legitimately live outside its roots — a
benchmark's subject trees, a sample project — declares those
top-level folders in the same file's `stray_ok` list (issue #283,
the demo's STRAY_OK as data): the declaration acquits those files
of the stray rule only, and the cap and the duplicate rule still
judge them. Vendored
`addons/` code is a legitimate home but is not capped or
dupe-scanned — it is not the project's code to rename. A tree whose
only scripts are vendored gets an INFO, not a PASS over nothing.
The oversize and duplicate verdicts ratchet against a cap baseline
(issue #338), file-cap's discipline: `design/script-cap-baseline.json`
records the standing oversize scripts with their sizes and each
duplicate basename with the paths it stands at (`--baseline` names
another file; an empty value disables the ratchet;
`--save-baseline` writes the current debt). Recorded debt stands
at exactly its recorded shape; new or grown debt fails; a recorded
entry that shrank, changed, or resolved fails until the baseline
is re-saved, so the file only ever shrinks. Strays are never
baselined — a stray is a placement error, not standing debt. A
`--limit` override judges under a different cap than the baseline
records, so it never consults or writes one.
