## Layout

```
benchmarks/
  README.md                  — this protocol
  subjects/<subject-id>/
    subject.md               — repo, pinned commit, license, why picked, seams
    job.md                   — the job card: the two prompts, check, calibration
    job-prompt-a.txt         — prompt A (direct), byte-identical per run
    job-prompt-b.txt         — prompt B (loose), byte-identical per run
    setup-prompt.md          — how the canonical setup prompt is sourced
    setup-manifest.md        — the yardstick for verifying a setup snapshot
    checks/                  — the mechanical success check + its fixtures
  runner/
    runner.py                — clone / prepare / snapshot-setup / verify
    record.py                — the recorder CLI: add rows; render the summary
    recordadd.py             — record: build and append one result row
    recordrender.py          — render: the summary's figures and text
    recordvalidate.py        — validate: the record's vocabulary and rules
    skillrecord.py           — the skills corpus recorder: add / coverage / render
    packrecord.py            — the pack programme's recorder: add / drain / compare / probe / render
    campaign.py              — derive a campaign's state and rows from its staged root; the isolation preflight and contamination verdict
  fixtures/
    packs/
      landing/               — the landing pack's composite fixture (issue #663): builder, spec, ground truth, configurations
  token_usage.py             — read `grok usage` into a row fragment
  results/
    (the records themselves stand as rows in the design
    database's State schema — GR #3068; this directory holds
    only their renders, written by the recorders' render acts)
    SUMMARY.md               — the rendered summary (starts "no runs yet")
    SKILLS-SUMMARY.md        — the skills summary, rendered by skillrecord.py
    PACKS-SUMMARY.md         — the pack summary, rendered by packrecord.py
```
