## The dated-entry append: `gameright status record-append`

Every agent desk keeps dated record files — intake
logs, session notes, memory files — and the filing
mechanics are identical everywhere: take the entry's
text, stamp it, append it in the file's standing
format, index it. This command (issue #1049) is
those mechanics as a tool; the Design Inbox desk's
own instance, bound to its chat's memory format,
stays local, and this is the general form:

```
gameright status record-append --file log.md --title "First entry" --entry "Body." --at 2026-12-17T21:05:00-06:00
```

An entry is its `--title` under the calendar date
of its `--at` timestamp (an ISO 8601 instant; the
date is read in the timestamp's own offset, as
written; no `--at` stands on the current UTC
instant). That pair — date and title — is the
entry's whole identity, derived from the inputs on
every run; no ledger is kept, so a re-run of the
same entry appends nothing and says so. The block
is the heading rendered from the format's `heading`
template, a blank line, and the entry text exactly
as handed (taken line-wise, its edge blank lines
trimmed, written in the stated LF form).
Blocks are separated by exactly one blank line; a
block stands when its heading line stands in the
file, and a standing block is never rewritten, even
when the handed text has moved on — append-only
means the first writing stands.

The index line is rendered from the `index_line`
template. The index is a separate file
(`index_file`, relative to the record file's
directory; the default is `INDEX.md` beside it)
whose lines append at its end, or a section of the
record file itself, under `index_heading`, whose
lines append at the section's end — and under an
in-file index the blocks append immediately before
the index heading: entries above, index last. A
line in the index region belongs to the entry when
it carries both the entry's date and its title:
byte-equal to the rendered line, it stands;
different, it is refreshed in place, at its own
position; absent, the line is appended.

The format is configuration (`--config`, a TOML
file): the two templates — each naming `{date}` and
`{title}`, either naming `{timestamp}`, no other
placeholder — and at most one index placement. A
target whose standing form the configuration
cannot match is refused in plain words, its bytes
untouched: a record or index file carrying CRLF
line endings, an in-file index whose heading a
non-empty record file does not carry, a template or
config defect, an empty entry, an unparseable
timestamp. A missing record or index file is
created. The judgment around an entry — what earns
one, how it is tagged — stays with the agent; the
tool files what it is handed. Over MCP the command
classifies as a **write**.
