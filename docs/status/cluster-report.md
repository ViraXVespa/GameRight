## The cluster report: `gameright status cluster-report`

The job loop's other half is the report a finished job closes
with. The constitution prescribes the same six fields for
every cluster — the change itself (its link or branch) and
the job id; every file cut with its bytes before and after;
the changelog entry's path; what still stands over the floor,
named; the next job the punch list names; the rough edges —
and `gameright status cluster-report` carries that format as
data, so a report is produced in it rather than remembered
in it:

- **Emit** (the default): print the report skeleton — the
  six fields in the constitution's order, each placeholder
  saying what the field carries. `--job <id>` stamps a job
  id from the tree's own constitution table into the
  skeleton; an id the table does not carry is refused in
  plain words, and so is a tree with no constitution (the
  format is the constitution's).
- **Check** (`--check <file>`): validate a filled report.
  Every field must be present, in order, and answered — an
  explicit "none" is an answer; silence and a leftover
  template placeholder are not. Every Files-cut row must
  carry a path and its bytes before and after, the
  changelog path must stand in the tree, and the job and
  next-job ids must stand in the tree's own job table.
  Every problem is named, all of them; a tree with no usable
  constitution leaves the ids unverified and caps the
  verdict at INFO, saying so. The checker validates the
  format and the references it can stand on — it does not
  re-measure the byte counts, whose provenance (the read
  that produced them) is the reporter's discipline.

Neither mode writes anything; over MCP the command
classifies as a **read**. It is provided by the
gameright-prove package, beside `bot-status`.
