## The credential-shaped class

The one shipped pattern class (issue #999), for the gap
the literal corpus cannot see: a leaked key in an issue
comment is findable by the corpus only if someone already
knows its literal string and lists it. The class is
pattern-based — the established secret shapes of the
prior art (gitleaks' anchored rules, trufflehog's
detectors): provider key and token formats with their
fixed prefixes (AWS access keys, GitHub and Slack
tokens), a private key's header line, a JSON web token's
three segments, a keyword-anchored credential assignment
whose value carries a digit or symbol mix, and a
high-entropy run — long, mixed-case and digit-bearing,
at or above 4.5 bits of entropy per character, a bar a
hex run (ceiling 4.0) can never clear, so commit SHAs
and checksums standing in prose are not leads.

The class is fenced from the prose corpus, on every side
the stated form names:

- **Named and off by default.** It runs only where the
  corpus carries its class line (`class	credential-shaped`).
  No line, no class — the run is the prose sweep alone,
  unchanged in every byte of its output.
- **Its own matcher.** The class's shapes are the
  class's, shipped with it; the prose matcher is
  untouched and stays literal. No corpus entry leaks
  into the class's shapes, and none of its shapes enters
  the corpus.
- **Its own stated form.** A match files as a
  *credential-shaped lead* — printed as its own list,
  logged with `class: credential-shaped`, the shape's
  name, and `action: reported` — never merged into the
  corpus's findings and never excised. A shape match is
  a lead for review, never a verdict that a secret
  stands there.
- **Masked.** A lead names the item, the shape and the
  line, and shows only the match's first four characters
  and its length: the matched string may be a live
  secret, so the lead points at the item and the human
  reads it there — the sweep copies it nowhere.

The class reads only the surfaces the sweep already
enumerates — issue and PR bodies and issue comments.
Committed files and history stay the literal corpus's
ground alone.
