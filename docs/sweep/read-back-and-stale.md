## Read-back and stale: the expectation checks

```console
$ gameright sweep read-back --surface ~/site/README.md --intended ~/staging/README.md
$ gameright sweep read-back --surface https://example.org/wiki/Home --intended ~/staging/home.md
$ gameright sweep stale --terms retired.txt --surface ~/site/README.md --surface https://example.org/wiki/Home
```

The family's expectation-based counterpart to the prose
and credential sweeps (issue #1044): one core — fetch a
surface, compare against an expectation, report
mismatches in plain words — under two read-only checks.
A surface is named by the caller, never enumerated by
convention: a local file, or a published page by its
URL. The checks edit nothing, ever; a fix is the
caller's act on the report. Both comparisons are
literal, in the corpus's discipline — text as written,
line by line over universal newlines, whitespace
significant — because a normalized comparison would
hide exactly the differences the checks exist to catch.

**Read-back** closes the loop on a landed edit: the
published surface against the intended text, the
staging copy the edit was made from. An exact read-back
is a PASS. Every differing line is reported with its
number and both readings, and every line standing in
one text with no counterpart in the other is named;
any difference is a FAIL — a landing is not verified
until its surface reads back as intended.

**Stale** makes a retirement take effect. The
retired-terms list is declared once, as an authored
file: one term per line, verbatim, matching literal and
case-sensitive, the list carrying its variants
explicitly as the corpus does. Every standing
occurrence across the named surfaces is reported with
its surface and line; a clean set is a PASS, any
standing occurrence a FAIL.

Two standing rules, both stated on the checks'
face. An unfetchable surface — a missing file, a failed
fetch, bytes that are not UTF-8 text — is a named state
in the report, never a silent skip and never a crash:
the remaining surfaces complete, and the run is a
FAIL, because a surface that could not be checked
stands unverified. And empty inputs are a plain
refusal, before any fetch: an intended text that
cannot be read or stands empty, a terms list that
names no terms, no surface named — a check over
nothing is a caller's error to name, not a clean
report to file.
