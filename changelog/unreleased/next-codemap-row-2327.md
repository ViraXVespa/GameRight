bump: patch
ship: no
kind: fixed

The code map carries the Grok Monitor's row (GR #2327). The visibility landing (PR #2343) added `grokmonitor.py` at the signal package's root, a folder more than one row claims, so the board's code-map check read it ambiguous and the landing sync left it standing; the file now stands placed in the surface adapter row, beside the agent feed's runner form whose shape it carries, and the check reads the whole tree mapped.
