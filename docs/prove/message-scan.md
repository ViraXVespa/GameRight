## Armed strings in commit messages: `gameright prove message-scan`

A commit message is a public surface with one armed reader:
the CI host reads the head commit's message for skip
directives — the bracketed verb/target forms and the checks
trailer — and suppresses every workflow run when one stands
there, while the suppressed state reads green. The directive
is an unauthenticated off-switch that travels in ordinary
prose, so `message-scan` (issue #839) refuses it before the
history lands or publishes, alongside whatever private
strings an adopter's own history must not carry. It is the
coupled form of DepthDriver's local `tools/message_scan.py`.

The check judges the commit messages of a git range, and the
verdict is named per commit: each commit in the range reads
PASS, or FAIL with the refused classes it carries named
beneath it. With `--range` unnamed, the head commit alone is
judged — the pre-PR gate shape, since the armed reader reads
exactly that message; a PR range (`origin/main...HEAD`)
judges the whole change, and the same command judges a
landing range. An empty range is an INFO, never a vacuous
pass, and a range git cannot read refuses in plain words.

A refused class is a name plus what it matches: needles,
substrings matched case-insensitively, and line patterns for
the forms that only count standing as a line. The built-in
registry carries the CI-skip directive in its bracketed and
trailer forms. An adopter adds its own classes in
`design/message-scan.toml`:

```toml
include_defaults = true        # optional; the built-ins judge

[[class]]
name = "the freeze word"
needles = [["fr", "eeze"]]
line_patterns = ["^signed-off-by:"]
```

A needle given as a list is joined from its fragments at
load, so a public tree can carry a class without the literal
ever standing in it; a needle given as a string stands as
written, for configs an adopter keeps private. Setting
`include_defaults = false` leaves only the adopter's own
classes judging. A malformed config — a class with no name,
a needle of no usable shape, a pattern that does not
compile — refuses in plain words and judges nothing: a
partial armed list silently at work is worse than no
verdict, and a `--config` naming a file that cannot be read
refuses the same way.

The refused strings are never written literally in the
check, its tests, these docs, or its output: the built-in
needles are assembled at runtime from fragments, a hit names
its class only — never the string — and a carrying commit
subject is quoted redacted, its refused spans replaced by
their class names, so the report does not become a fresh
carrier of the string it names.
