## How the tools behave

Commands are built for agent callers as much as for people: stdout
stays short by default, every command ends with a single
machine-readable `RESULT` line that maps to its exit code, and
detail goes to run logs under `_logs/` that a summary command
reads back in brief. A target that is missing or unknown degrades
to a plain-words result — never a stack trace — and a missing
external program fails in plain words naming what to install.
Token efficiency is a design requirement, not a nicety: a fresh
session should be able to boot, find, and prove without
assembling context from hundreds of KB of routing docs.
Whether the requirement is met is measured, not asserted —
the record is [Token efficiency — the evidence, as it
stands](token-efficiency-the-evidence-as-it-stands.md#token-efficiency--the-evidence-as-it-stands) below.
