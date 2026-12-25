"""The run's state is one of ``clear`` (every entry ran
and exited 0 → PASS), ``missed`` (a non-zero exit,
none unrunnable → MISS, exit FAIL), ``defective``
(an unrunnable entry, or a malformed declaration),
and ``unverified`` (the declaration could not be
read, or none is declared anywhere) — never a
vacuous PASS over a set the gate did not read.
Provenance rides on the verdict's face: the
declaration's path, the tree, the read instant, and
every entry's declared command beside its outcome.
The gate itself writes nothing; a declared check's
own writes are that check's business, as the
family's baseline savers already establish.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status landing-check`` is a **write**, and MCP
dispatch refuses it outright (the ``doc mcp`` shape):
the call executes the tree's declared commands, which
is a local CLI surface — a caller who could name a
tree and its config through the server would hold
arbitrary code execution by declaration.
"""
