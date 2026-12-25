## Output modes: rolling or archive

The packet content is identical either way; the mode governs
only persistence.

- **Rolling** (the default): one file, `status-packet.json` in
  the watching tree, always holding the latest run.
- **Archive**: one stamped file per run under `status-packets/`
  (`<requester>-<YYYYmmdd-HHMMSS>.json`), retained — the mode
  that makes timer-driven progress reports browsable over time.
