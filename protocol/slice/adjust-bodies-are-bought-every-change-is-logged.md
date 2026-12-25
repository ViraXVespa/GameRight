## Adjust: bodies are bought, every change is logged

The index is a budgeting instrument: it spends context only
where a name proves relevant. The escalation is deliberate
friction — a file's **names** first; `add-file` for a whole
small file; `add-func PATH NAME` to put one function's body
in the packet. A line range on a GDScript file converts to
its covering funcs, so a range never slides under an edit.

Every op appends its argv and reason to
`_logs/gather/delta.jsonl`. `slice plan --refresh` re-seeds
the index from the map and **replays the log**, so maintained
state survives re-derivation; `--clean` drops the log's ops
instead. An unstated reason stands in the log as `(none)` — a
stated absence, never a silent one.

`adjust report --text ...` writes the gather report, and
with `--halt REASON` also the halt file: while a halt stands,
`slice open` refuses to launch, naming the reason.
