bump: patch
ship: yes
kind: fixed

The design-note dispatch (GR #3161) re-runs its act entire — the schema apply and the dispatch together, in a fresh transaction, bounded at three attempts — where the server aborts the transaction whole (the deadlock and serialization classes, named by SQLSTATE): two design acts in flight can form a lock cycle the deadlock detector settles by aborting one, and the aborted act's statement was lost with it, the failure surfacing as a raw traceback the live suite's protocol leg filed as its hole. A failure of any other class and a stated refusal are never re-run, and a connection lost mid-commit is never re-fired. The live suite's refusal evidence now carries the refused act's tail, where the refusal's name stands, instead of a head truncation that filed a repro unable to name its own failure.
