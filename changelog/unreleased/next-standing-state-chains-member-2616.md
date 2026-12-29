bump: patch
ship: yes
kind: fixed

The standing-state specimen (issue #2616) reads the composed state's member set whole again: its closed set, written before GR #2575's chain form landed, named sixteen members while the composed document carries seventeen — the `chains` member the chain record form's design (design/signal-chain-record.md) states, built in PR #2603 and exercised by the chain form's own specimens. The specimen's set is restated to the standing composition, `chains` standing in it, and a spot-check in the specimen's own form pins the member over its fixtures, which author no chain: the member carries the empty array. The specimen stays exhaustive — no assertion weakened — and the member's substance stands untouched; the set had been restated for `doors` when GR #2011's member landed, and GR #2575's flight moved the composed-inventory specimens without restating this one.
