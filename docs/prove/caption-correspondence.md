## Caption correspondence: `gameright prove caption-correspondence`

Exhaustive rendered-vs-stated text equality over a built
artefact (issue #640). Where the checks above judge a tree,
this one judges a *built surface*: every card the artefact's
card texts name must be presented, exactly once, with
equal text — over the whole population, never a sample. The
gap it closes is the sampled correspondence read: a defect
whose shape is runs (86 blank cards in a row) is invisible to
a sample, and was found in practice by a human count one full
pass late (234 of 384 presented cards blank at one stop of
the theoviralogy Session 8 pair-15 screening).

```
gameright prove caption-correspondence --artefact <file-or-dir> --card-texts <file.json> [--card-attr data-card] [--population]
```

- The artefact is one HTML file, or a directory whose
  `.html` files are all read. A *card* is an element carrying
  the card attribute (`--card-attr`, default `data-card`):
  the attribute's value is the card's identity, and its
  rendered text — its subtree's text, script and style
  subtrees excluded, block boundaries read as word
  boundaries — is what the card presents.
- The card-texts file is JSON: a list of
  `{"card": <id>, "text": <text>}` entries, the artefact's
  own record of what each card is stated to say.
- Equality is judged on the whitespace-collapsed form of
  both sides (rendering collapses whitespace; nothing else
  is normalized — case and punctuation are the text).
- Every mismatch is reported with its card identity, in five
  shapes: `blank` (stated text non-empty, presented
  text empty), `mismatch` (both texts shown), `unpresented`
  (stated, never presented), `unstated` (presented
  with no stated text — judged only under `--population`,
  which joins the presented cards to the population) and
  `duplicate` (an identity standing more than once on either
  side). Any mismatch fails the gate.
- A run that examined no cards is INFO, never a vacuous
  pass; an input the caller named that cannot be read or
  parsed is refused in plain words as a FAIL.

A build pipeline runs it — with `--population` — as a
shipping gate before any review pass is convened: a build
with any blank or mismatched presented card does not reach
the reviewers. It is a standalone command, not an umbrella
selection: its trigger is the build, not a diff, and its
failures carry no drift / claim / stale class.
