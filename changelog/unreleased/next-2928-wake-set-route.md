bump: minor
ship: yes
kind: added
---

The wake set read (GR #2928, under the Author's declaration entered as statement 73 on design/signal-consumption-wake-and-reread.md: a reader's read is a query for the set it needs): the serve gains a credentialed `/wake-entries` route answering one desk's wake set in its own form — the entries routed to the named consumer, open, past the reader's cursor, in the wake form's fields, read as one query over standing_wake_entries (domainread.read_wake_entries). The wake hooks — the composed state's one standing external readership — take this route as their read, and no reader of the wake set composes or transfers the whole standing state for the slice it consumes. The composed `/state` document stands for its remaining consumers, named on GR #2928's face; its retirement completes when its consumer census reads zero.
