# How to re-tune

Status: record
Read when: img-keyer-constants: how to re tune

One constant at a time; run the keytest
(`python3 -m unittest discover -s packages/gameright-img/tests`,
deps-complete) and read which metric moved — the metrics record
what each constant protects. If a truth matte must move,
regenerate the goldens only through
`tests/golden/generate_golden.py` — the tool's own generation
path, as the demo made its truths — never by hand, and update
this record with the new value's case in the same PR.
