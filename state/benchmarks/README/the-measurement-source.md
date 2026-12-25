## The measurement source

Token counts come from Muse's own per-agent usage records. Every agent
session is recorded in the `agent.agent_message_token_usage` table
(`agent_id`, `message_id`, `input_tokens`, `output_tokens`); summing one
benchmark agent's rows by its `agent_id` gives that run's totals.

The suite's sessions run on the Muse runtime — the runtime whose
records these are. The model is the hub's campaign choice: one model
for every session of a batch (Confounds), named on every row
(`--model`). The choice lives in the campaign record — the hub's
commissioning note for the run (its issue or run note) — which
the hub hands to the agent with the commission, as an input to
the run: the agent takes the model from it, and no session is
dispatched under a record that does not name one. The documents
state the requirement; the record the agent is handed states
the value.
A row produced by another runtime names that runtime's
instrument instead (The instrument is named).

Semantics, stated once and used everywhere:

- **Input tokens** = the total tokens processed across the session,
  including context re-reads on each turn. This is the standard
  session-consumption figure, and the fair one: every arm is measured
  identically.
- **Output tokens** = the tokens the agent generated.
- **Headline = input + output**, with the split always reported alongside.

The hub retrieves the numbers by `agent_id` after each trial completes and
records them with `runner/record.py`. The suite's scripts never query the
database themselves; the numbers are passed in as recorded facts.

Also recorded per run: tool calls, turns, success (binary, by the subject's
own check — a failed job counts as failed regardless of tokens), the agent
and model ids, the GameRight version in play, the Godot version the host
reported (see below), the job prompt's SHA-256, any drift observed (see
Prompt discipline), and the date.
