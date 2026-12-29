---
bump: patch
ship: yes
kind: changed
---

The judge's once-per-landscape census cache stands in its own module (issue #2639). The cure that derived the dist-records census once per landscape carried judge/records.py to 10,553 bytes, over the tree's 10,000-byte file cap; the cache machinery — the landscape key and the memo it keys — is a separable concern and moves to gameright.core.judge.landscape whole, with records.py keeping the one-call delegate its judge_for read already used. No behaviour moves: the same key, the same derivation, the same facade lookup the specimens patch.
