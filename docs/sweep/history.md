## History

`--history` extends the enumeration to committed files:
the tip and every commit, read by grepping a local clone
(`--clone DIR`). GitHub code search is blind to committed
files — it answered 0 for a class a clone+grep then found
in four files — so the sweep never reads them that way.
History hits are reported, never excised: rewriting
history is its own governed act, not this tool's.
