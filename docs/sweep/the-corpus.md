## The corpus

The banned class is named by a pattern corpus file — one
literal pattern per line, each line carrying a class tag:

```
grant	You have my blanket approval for the Lantern archive.
record	blanket approval for the Lantern archive and the Beacon archive, as well
```

- `grant` — an invocation of the class: text that *uses*
  the banned thing.
- `record` — a ruling record or provenance recital: text
  that *records* the banned thing.

Matching is literal and case-sensitive. The corpus carries
its variants explicitly — a normalized matcher would widen
what the corpus's author wrote, silently.

A corpus may also carry a *class line* — `class` and a
class name, in the same tab-separated form — enabling one
of the shipped pattern classes. The enabling is an
authored act, recorded where the corpus is recorded,
exactly as a corpus entry is; a class is off unless a
corpus names it, and a class line naming no shipped class
refuses the run in plain words. One class ships today:
[the credential-shaped class](the-credential-shaped-class.md#the-credential-shaped-class).
A corpus still names at least one pattern of its own —
the class rides a prose sweep, it does not stand in for
one.
