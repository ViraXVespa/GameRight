## The approval gates: `gameright status gates-check`

The checks above face the watched repos and the house's
reporting channel; this one faces the house's own
restraint. The Author places work behind her approval,
her certification, or a named condition, and the
coordinating chat keeps the live registry of those
gates in `gates.md`: each entry names the held work,
the gate, what it releases on, and its state. The
registry exists because of a failure — a go-signal sent
on a desk's completion report while the Author's
certification gate was still outstanding, the gate
existing in prose memory with nothing consulting it at
signal time. This check is the consultation, mechanized.

The registry is read fresh on every run and never
edited — releases are recorded in it by the coordinating
chat on the releasing event. The path resolves in order:
`--registry PATH`, then the `gates:` path a profile (or
the top level) declares in `design/status.yaml`, then
`gates.md` at the watching tree's root — the coordination
root that holds `design/status.yaml`, where the live
registry sits. With `--registry` the config is not loaded
at all: the registry is the run's only input.

Every entry — a `## G-N · <title>` section — must carry
its held work (`**Held work:**`), its gate (`**Gate:**`,
or `**Gates ...:**` where a gate has parts), and its
state (`**State:**`), and the state word must be one of
the registry's own vocabulary: WAITING, RELEASED,
PARKED. A gate marked RELEASED must cite its releasing
event on its State line — a date and a source (a URL, an
issue or PR reference, or a commit). The defect classes
are named: **malformed** (a missing field, two entries
under one gate id, or a registry with no entries at
all), **unknown-state** (a word outside the vocabulary),
and **uncited-release** (a release standing on a report
instead of a record). A registry that cannot be read is
**unverified**, never an empty pass. The verdict names
every gate's state with its provenance, and the run
fails on any state but sound:

```
gameright status gates-check --root ~/workspace/coordination
```

This one is standalone only, deliberately, like
receipts-check: the registry is consulted at signal
time — an event, not a cadence — and a section in the
generated packet would be a stale copy of a file whose
whole point is to be read fresh at the moment of the
signal. The `gates:` key is declared in the config
schema so the path has one named home.

An entry may also carry an `**Override:**` field: the
Author's word releasing that one gate for one signal,
recorded on the entry — the signal gate's only
override path, below. An override that cites nothing
(no date, no source) is a fourth named defect,
**uncited-override**: her word stands on a record, or
it does not stand.
