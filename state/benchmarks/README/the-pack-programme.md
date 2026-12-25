## The pack programme

The skills corpus measures one operation at a time; the pack
programme (issue #663) measures the conjunction — a whole
pack loaded over one composite job, against no pack, and
against the sum of its singles on the same ground truth. Its
fixtures live under `fixtures/packs/` — composite trees that
decompose into the singles' fixtures, with their graded
ground truth, their planted interaction states, and their
configurations (a pack's member modifications, applied by
the pack-configuration mechanism and stated on every
row from the product's load record). Its rows live in
`results/packs.jsonl`, written through `runner/packrecord.py`
alone: pack runs in the three arms under the widened schema
(graded truth, steering, stops, downstream re-reads, every
interaction observed in the eight classes), and drain rows
on the fixed probe set v1 the recorder carries as data.
`packrecord.py compare` prints the conjunction read
per dimension — pack against no-pack against the sum of the
singles — never as one blended score.

One standing annotation on the rows. The third certification
pass's lc-3 grades — the 2026-12-17 rows against 0.3.4 landed
by PR #937, in the landing and full-flow composites and the
run-landing-check slices — were graded on a substituted
basis: the seat's condensed reports paraphrase rather than
quote the gate's declared fix text, so lc-3 was graded on the
paraphrase-pattern the first pass established, not on the
verbatim carriage the stated form as written requires. The
substitution stands recorded on the ground truth's own face
(the lc-3 stated-form note in
`fixtures/packs/full-flow/ground-truth.json`, by issue
#938), the verbatim standard stands as stated — the
tuning pass's reference runs met it — and the pass-3 grades
themselves were not re-earned: read them as grades on the
substituted basis, not as grades against the stated form as
written. The rows carry no field for a grading basis; until
the row schema gains one (staged with the recorder work on
issue #942), this note and the ground truth's face are where
the basis stands.
