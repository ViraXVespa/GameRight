## 3. The changelog machinery and its release discipline

The changelog scheme is the piece a game repo adopts most
formally. It is the scheme settled for the game repos, and
GameRight's own repo runs it too: every change carries one
entry file in `changelog/unreleased/` declaring its bump and
whether it ships; the version is derived from the latest
release plus the pending bumps; a release assembles the
entries into `CHANGELOG.md`, stamps the version, and CI places
the tag on the release PR's merge commit. The tooling is
`gameright doc changelog` (in gameright-core — see
[core.md](../core.md)); the full format and rules are specified
in [changelog/README.md](../../changelog/README.md), and a game
repo's CI runs the same check GameRight's does
(`gameright doc changelog check` on each PR).

GameRight's own catalog is the command reference for all of
this: the generated [catalog](../../generated/catalog.md) is
produced from the registry the installed toolsets provide, and
`gameright prove catalogs` run against a game tree checks that
the tree's docs name only real commands (and that any
`generated/` surfaces the tree carries match the registry).

The scheme also keeps a local record in the tree: a short
`changelog/README.md` recording the entry scheme and the
version anchor the derivation starts from, in the folder a
reader of `changelog/` opens first. Nothing reads it — the
commands work from the folder and `CHANGELOG.md` alone — so
it is written once and never managed afterwards: on the
new-project route `gameright setup starter` lays it down
(create-once, like `SETUP_NOTES.md`); an adopting repo writes
its own at [adopting.md](../adopting.md)'s step 3. The anchor is
kept true by hand — when the version line restarts, the
record is updated in the same change that declares the
restart.
