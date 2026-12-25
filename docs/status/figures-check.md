## The figures: `gameright status figures-check`

The checks above face boards and registries; this one
faces the counts a filing claims about its own record
files. Verification work repeatedly turns on figures
an agent extracted by reading files by eye, and the
errors live exactly there — a filing claiming 20
mechanism-fired pairs where its own registry held 19
entries with 50 receipts in all, a headline count whose
parenthesized components summed to 2 less than the
headline, both caught by hand-counting at
agent-attention prices. The extraction is fully
deterministic; only the pricing of a disagreement is
judgment, and that stays with the agent reading the
output. This check is the extraction, mechanized: it
reports counts, it does not price them (issue #1046).

The run is handed its inputs directly — `--source
PATH`, repeatable, and no config is loaded:

```
gameright status figures-check --source registry.json --claims filing-claims.txt
```

From each source it extracts the counts the record
actually contains, each printed with its file and the
line or key path it came from. A JSON registry yields
every list's count and every numeric leaf, named by
key path, plus — over a list of record objects — each
field's total over the entries carrying it
(`entries[].receipts`: the sum of the per-entry
receipt counts). A markdown table yields its data-row
count and the sum of each column whose data cells all
parse as numbers. A stated verdict line — a line
whose whole content is `Label: 19`, bulleted or with
the label in bold — yields its labelled count; a
headline carrying its components (`Label: 20 (12 +
8)`) is checked against itself, and components that
do not sum to the headline stand as a
**self-disagreement** on the line they stand on.

`--claims PATH` names the filing's claimed figures,
one per line: `<name> = <figure>`, or `<file> :: <name>
= <figure>` to name the figure in one source file. A
line in neither form is a **malformed claim**, named
with its line. Each claim is printed beside the
extracted figure it names: a differing figure is a
**claim-mismatch**, a name no source carries an
**unmatched claim**, a name standing more than once
across the sources an **ambiguous claim**. The state
is `agree` when every supplied claim matches,
`extracted` when none were supplied, `disagreed` when
any disagreement stands, and `unverified` when a
source could not be read — or yielded no figures at
all in the shapes the check reads, since a named
record that reads as nothing may be a drifted format,
and a vacuous agreement over it would be no agreement
at all. The run passes on `agree` and `extracted` and
fails otherwise. Like receipts-check and gates-check
it is standalone and read-only: the sources are
re-read fresh on every run and nothing is written.
