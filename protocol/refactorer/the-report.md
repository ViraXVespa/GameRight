## The report

Every job closes with the same report, in the change's
description, where the owner reads it:

- the change itself (its link or branch), and the job id;
- every file cut: its path, and its bytes before and
  after;
- the changelog entry's path — every change ships one,
  never omitted;
- what still stands over the floor or its budget, named,
  so the leftover is a list and not a surprise;
- the next job the punch list names;
- the rough edges: anything the job found that it could
  not fix inside its scope.

The format lives as data in the toolset, not only in this
page: `gameright status cluster-report` prints the report
skeleton, and `gameright status cluster-report --check
<file>` validates a filled report against it — every field
present and answered, the job ids standing in this table,
the changelog path standing in the tree. A report is
produced in the format, not remembered in it.

Findings outside a job's scope are filed as issues (or
tasks) at the moment they are found — never fixed in
passing, and never left behind in a chat log. Every number
in a report names the read that produced it (the command
and its output); anything not measured is labelled an
estimate.
