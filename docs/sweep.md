# Sweep: the public-surface sweep

Status: current
Read when: clearing a banned text class off a repo's public surfaces

For desks clearing a banned text class off a repo's public
surfaces — the work the house did by hand three times in one
day on 2026-12-14: enumerate every hit, classify each one,
excise the standard shapes, verify every edit byte-for-byte,
and write the per-item log. The mechanical half of that work
is this tool. The judgement half stays where it belongs:
with the desk.

```console
$ gameright sweep surface --repo OWNER/REPO --patterns corpus.txt
$ gameright sweep surface --repo OWNER/REPO --patterns corpus.txt --history --clone ~/clone
$ gameright sweep surface --repo OWNER/REPO --patterns corpus.txt --dry-run --log sweep.jsonl
```

| Job | Open |
| --- | --- |
| The corpus | [the-corpus.md](sweep/the-corpus.md) |
| The classification | [the-classification.md](sweep/the-classification.md) |
| The excision, and its verification | [the-excision-and-its-verification.md](sweep/the-excision-and-its-verification.md) |
| History | [history.md](sweep/history.md) |
| The log | [the-log.md](sweep/the-log.md) |
| The credential-shaped class | [the-credential-shaped-class.md](sweep/the-credential-shaped-class.md) |
| Read-back and stale: the expectation checks | [read-back-and-stale.md](sweep/read-back-and-stale.md) |
| Retire-verify: the retirement verifier | [retire-verify.md](sweep/retire-verify.md) |
| Retire-act and retire-restore: the verified-dead actuator | [retire-act-and-restore.md](sweep/retire-act-and-restore.md) |
