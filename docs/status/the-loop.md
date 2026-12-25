## The loop

1. **Configure** (optional): name the watched repos in the
   watching tree's `design/status.yaml` — or skip the file and
   pass `--repo` on each run.
2. **Run**: `gameright status packet` (from the watching tree, or
   with `--root`). It prints a one-line summary per repo and
   writes the packet file.
3. **Report**: read the packet and write the status report from
   its fields (the mapping is below). Nothing else needs looking
   up. Where the report wiring is configured (deadlines, a
   checkpoint, a bullets file — see *The wired report*, below),
   `gameright status report` does steps 2–3 in one run and
   prints the finished report.
