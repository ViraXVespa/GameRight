## Output modes: rolling or archive

The packet content is identical either way; the mode governs
only persistence.

- **Rolling** (the default): one file, `status-packet.json` in
  the watching tree, always holding the latest run.
- **Archive**: one stamped file per run under `status-packets/`
  (`<requester>-<YYYYmmdd-HHMMSS>.json`), retained — the mode
  that makes timer-driven progress reports browsable over time.

Either way, the run also writes the packet's **digest** beside
it (`status-packet-digest.json` in rolling mode,
`<requester>-<YYYYmmdd-HHMMSS>-digest.json` in archive mode):
the report's ordinary read — the two clocks, per repo the
issue/PR counts, the door counts, the roadmap's headline
figures, and the run's named exceptions — derived whole from
the packet. A status report reads the digest; the packet
stands whole beside it for the deep read (the per-item lists,
the derivation prose, the door misses' rows).
