## The friction scrape: `gameright status friction-scrape`

DepthDriver's desks append friction entries to a house
pool file the moment they hit GameRight friction, and
the GameRight desk's scrape converts what holds up
into issues. The scrape ran on a 4-hourly cadence and
nothing fired on the append itself, so every entry
waited up to four hours for conversion. This command
is the machinery the append trigger and the cadence
now share (issue #639), in three parts:

- **The pending read** (the bare run): the pool's
  entries — the `### ` headings under its
  `## Entries` section, in file order — against the
  consumed set, naming every entry no scrape has
  dispositioned as a `Friction pending:` line. The
  consumed set is the headings the state file's
  scrape-run sections record, matched against the
  pool's own headings: a heading may itself contain
  ` — ` (a desk's name can — "Video B — Backup"), and
  one heading may stand as another's prefix, so the
  match is the pool's to make, never a split on the
  separator. Items under the state file's
  `## Not consumed` section do not count — that
  section lists what a scrape deliberately left
  open — and a later run section recording the same
  heading supersedes it. This one computation is
  both paths' read: the append hook fires on it, and
  the cadence run reads it as its worklist.
- **The consume act** (`--record HEADING — NOTE`,
  repeatable, with `--run LABEL`): a scrape records
  its dispositions in the state file through the
  act, in the file's own form — one `## <run>`
  section, one `- <heading> — <note>` line per
  entry, the state file created with its standing
  header when absent. The act validates before it
  writes: a heading the pool does not carry is
  refused by name and nothing is written, and a
  heading already consumed is named as
  already-consumed and never recorded twice. That
  is the dedupe law made mechanical: whichever path
  consumes an entry first, the other's pending read
  no longer offers it, and a second recording is a
  named no-op, not a duplicate.
- **The fired set** (`--fired PATH`, `--record-fired`):
  the append hook's own state, a JSON list of the
  headings it has already fired on. The read names
  the fire set — pending entries not yet fired on —
  as `Friction fire:` lines beside the pending set,
  and `--record-fired` writes the fired set back
  with the fire headings added. The hook's real runs
  pass it; its dry runs never do, so a dry run
  consumes no detection. An entry whose wake was
  lost stands fired-but-unconsumed and is not
  re-fired: the cadence backstop is its guarantee.
  The line shapes are a contract the hook reads by:
  a `Friction fire:` line names exactly one fired
  entry's heading, and the fired-set record the
  `--record-fired` write leaves rides its own
  `Friction fired set:` line at every fire count,
  zero included — a summary under the entry prefix
  would read to the hook as an entry (issue #775,
  where the record line did exactly that and the
  hook woke on the sentence while the check read
  fire=0). The hook's wake condition is the check's
  own RESULT stated form (fire>0); the entry lines
  are the wake's payload, never its trigger.

The hook itself is carried in the hook estate
(GR #2903) — gameright-core's
`data/hook-estate/scripts/gameright-friction-append.sh`,
installed into `~/hooks/` by
`gameright setup hook-estate` beside the house's other
hooks ([setup/hook-estate.md](../setup/hook-estate.md)).
It is a thin shell over this command, following the
house hook protocol (one terminal wake or silent
decision; the wake payload names the fired entries,
and the scrape the wake carries runs for exactly
those); the 4-hourly scrape cadence remains as
backstop, its role changed from the only route to the
guarantee behind the trigger.

The scrape's reporting carries the same discipline
on both routes: a run that consumed entries appends
exactly one note to the desk's receipts pool,
stating what it consumed and filed; a run that
consumed nothing and filed nothing appends nothing
— silence is a lawful scrape output, and a
paragraph whose whole content is that nothing
happened is a defect (issue #775: the woken runs'
unconditional self-receipt taxed three consecutive
receipts batches with copies of the zero-entry
paragraph). The rule stands in both routes'
instructions — the hook definition's prompt and
the backstop cadence's body — beside this
stated form.

The run's states: `sound` (both files read, the pool
in its shape), `defective` (the pool carries no
entries in its shape — the format drifted, and a
"nothing pending" over a drifted pool would be a
vacuous pass), and `unverified` (a file that had to
be read could not be — a missing pool among them). A
missing state or fired file reads as its empty set:
the files are created by their first write, so
absence is a state, not a gap. The run fails on any
state but sound. The command is classified **by its
arguments** in the MCP access table: the bare run
reads and writes nothing; `--record` and
`--record-fired` write, so those runs write.

```
gameright status friction-scrape --pool ~/workspace/coordination/gameright-friction-pool.md --state ~/workspace/gameright-chat/friction-scrape-state.md
gameright status friction-scrape --pool POOL --state STATE --record "2026-12-15 · Desk · \`surface\` — holds up; filed as #000." --run "2026-12-15 scrape (append trigger)"
```
