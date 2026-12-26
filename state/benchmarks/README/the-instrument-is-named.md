## The instrument is named

New rows name the token counter that produced the figures
(`--instrument` on `runner/record.py add`). The summary does not pool
two counters into one median. A comparison whose arms name a counter
names each counter, and cross-instrument figures are not silently
combined. Rows already in the record predate the field. They are the
Muse source named above and are not backfilled. An empty instrument
on those rows means that source. New rows from the suite's own Muse
sessions name the instrument `muse:agent.agent_message_token_usage`.

`state/benchmarks/token_usage.py` reads a Grok Build session through
`grok usage` and emits the row's token fields with the instrument
`grok-usage`. Input is the session's `inputTokens` (tokens processed,
including cache re-reads). Output is `outputTokens`. Total is
`totalTokens`, and the script refuses the row unless total equals
input plus output. The headless `--output-format json` split, where
`input_tokens` is uncached only, is a different counter and is not
accepted.
