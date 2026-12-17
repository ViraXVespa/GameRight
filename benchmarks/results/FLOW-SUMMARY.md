# Flow benchmark summary

Rendered by `runner/flowrecord.py render` from `flow.jsonl`. Do not edit by hand.

Rows from tree builds are programme evidence only; public claims wait for released-version measurements (the #110/#188 bar). Medians are over successful runs only, quoted at n>=3 successful runs; failed runs count in the cell's success rate. An efficiency figure counts only on a usable result (design §5).

Scope: the flow subjects are tiny planted trees (2–3.5 KB); these figures measure those shapes.

## Cells

| Subject | Arm | G scenario | Runs | Complete | Success rate | Median total tokens (successful) |
|---|---|---|---|---|---|---|
| flow-bug-vault | control | — | 3 | 3 | 3/3 | 613672 over 3 |
| flow-bug-vault | full | gameright-flow | 3 | 3 | 3/3 | 891779 over 3 |
| flow-bug-vault | g-agent | — | 3 | 3 | 3/3 | 975178 over 3 |
| flow-bug-vault | g-agent-terse | — | 3 | 3 | 3/3 | 850634 over 3 |
| flow-bug-vault | g-off | disabled | 3 | 3 | 3/3 | 784797 over 3 |
| flow-bug-vault | no-packet | no-packet | 3 | 3 | 3/3 | 675409 over 3 |
| flow-bug-vault | p-off | — | 3 | 3 | 3/3 | 839927 over 3 |
| flow-bug-vault | pick | — | 3 | 0 | 0/3 | — |
| flow-bug-vault | session-plan | session-plan | 3 | 3 | 3/3 | 696092 over 3 |
| flow-bug-vault | u-off | — | 3 | 3 | 3/3 | 656502 over 3 |
| flow-bug-vault | u-terse | — | 3 | 3 | 3/3 | 841945 over 3 |
| flow-docs-survey | control | — | 3 | 3 | 3/3 | 624539 over 3 |
| flow-docs-survey | full | gameright-flow | 3 | 3 | 3/3 | 917140 over 3 |
| flow-docs-survey | g-agent | — | 3 | 3 | 3/3 | 981169 over 3 |
| flow-docs-survey | g-agent-terse | — | 3 | 3 | 3/3 | 883962 over 3 |
| flow-docs-survey | g-off | disabled | 3 | 3 | 3/3 | 787612 over 3 |
| flow-docs-survey | no-packet | no-packet | 3 | 3 | 3/3 | 734173 over 3 |
| flow-docs-survey | p-off | — | 3 | 3 | 3/3 | 782027 over 3 |
| flow-docs-survey | pick | — | 3 | 0 | 0/3 | — |
| flow-docs-survey | session-plan | session-plan | 3 | 3 | 3/3 | 749942 over 3 |
| flow-docs-survey | u-off | — | 3 | 3 | 3/3 | 685717 over 3 |
| flow-docs-survey | u-terse | — | 3 | 3 | 3/3 | 964539 over 3 |
| flow-feature-ledger | control | — | 3 | 3 | 3/3 | 672816 over 3 |
| flow-feature-ledger | full | gameright-flow | 3 | 3 | 3/3 | 896259 over 3 |
| flow-feature-ledger | g-agent | — | 3 | 3 | 3/3 | 918098 over 3 |
| flow-feature-ledger | g-agent-terse | — | 3 | 3 | 3/3 | 966001 over 3 |
| flow-feature-ledger | g-off | disabled | 3 | 3 | 3/3 | 839090 over 3 |
| flow-feature-ledger | no-packet | no-packet | 3 | 3 | 3/3 | 617293 over 3 |
| flow-feature-ledger | p-off | — | 3 | 3 | 3/3 | 928791 over 3 |
| flow-feature-ledger | pick | — | 3 | 0 | 0/3 | — |
| flow-feature-ledger | session-plan | session-plan | 3 | 3 | 3/3 | 860272 over 3 |
| flow-feature-ledger | u-off | — | 3 | 3 | 3/3 | 731544 over 3 |
| flow-feature-ledger | u-terse | — | 3 | 3 | 3/3 | 909739 over 3 |

## Per-cell detail

### flow-bug-vault — control

- complete — quality pass, usability usable; tokens in 381715 / out 1644; steps 4; tool calls 14; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 610109 / out 3563; steps 4; tool calls 24; reads beyond packet 3.
- complete — quality pass, usability usable; tokens in 823909 / out 4038; steps 4; tool calls 32; reads beyond packet 3.

### flow-bug-vault — full (G: gameright-flow)

- complete — quality pass, usability usable; tokens in 706064 / out 3057; steps 4; tool calls 30; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 896550 / out 4428; steps 4; tool calls 34; reads beyond packet 3.
- complete — quality pass, usability usable; tokens in 887632 / out 4147; steps 4; tool calls 32; reads beyond packet 1.

### flow-bug-vault — g-agent

- complete — quality pass, usability usable; tokens in 657025 / out 3835; steps 4; tool calls 32; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 978156 / out 5480; steps 4; tool calls 34; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 969809 / out 5369; steps 4; tool calls 34; reads beyond packet 0.

### flow-bug-vault — g-agent-terse

- complete — quality pass, usability usable; tokens in 769751 / out 3663; steps 4; tool calls 40; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 846640 / out 3994; steps 4; tool calls 30; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 853017 / out 4253; steps 4; tool calls 30; reads beyond packet 0.

### flow-bug-vault — g-off (G: disabled)

- complete — quality pass, usability usable; tokens in 635656 / out 3142; steps 4; tool calls 24; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 780805 / out 3992; steps 4; tool calls 30; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 785201 / out 3626; steps 4; tool calls 30; reads beyond packet 3.

### flow-bug-vault — no-packet (G: no-packet)

- complete — quality pass, usability usable; tokens in 702428 / out 3273; steps 3; tool calls 30; reads beyond packet 3.
- complete — quality pass, usability usable; tokens in 671810 / out 3599; steps 3; tool calls 26; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 669593 / out 3446; steps 3; tool calls 26; reads beyond packet 2.

### flow-bug-vault — p-off

- complete — quality pass, usability usable; tokens in 776416 / out 4200; steps 4; tool calls 28; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 842651 / out 4124; steps 4; tool calls 30; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 835199 / out 4728; steps 4; tool calls 30; reads beyond packet 2.

### flow-bug-vault — pick

- failed — quality unproved, usability unusable; tokens unmeasured (see notes); steps None; tool calls None; reads beyond packet None.
- failed — quality unproved, usability unusable; tokens unmeasured (see notes); steps None; tool calls None; reads beyond packet None.
- failed — quality unproved, usability unusable; tokens unmeasured (see notes); steps None; tool calls None; reads beyond packet None.

### flow-bug-vault — session-plan (G: session-plan)

- complete — quality pass, usability usable; tokens in 654356 / out 3842; steps 3; tool calls 24; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 691624 / out 4468; steps 3; tool calls 30; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 706784 / out 4617; steps 3; tool calls 30; reads beyond packet 0.

### flow-bug-vault — u-off

- complete — quality pass, usability usable; tokens in 584572 / out 2114; steps 4; tool calls 22; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 669871 / out 3260; steps 4; tool calls 24; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 653713 / out 2789; steps 4; tool calls 24; reads beyond packet 1.

### flow-bug-vault — u-terse

- complete — quality pass, usability usable; tokens in 838205 / out 3740; steps 4; tool calls 32; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 899671 / out 3621; steps 4; tool calls 34; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 707695 / out 3570; steps 4; tool calls 32; reads beyond packet 2.

### flow-docs-survey — control

- complete — quality pass, usability usable; tokens in 621280 / out 3259; steps 4; tool calls 28; reads beyond packet 5.
- complete — quality pass, usability usable; tokens in 630551 / out 4252; steps 4; tool calls 30; reads beyond packet 6.
- complete — quality pass, usability usable; tokens in 514121 / out 3240; steps 4; tool calls 26; reads beyond packet 5.

### flow-docs-survey — full (G: gameright-flow)

- complete — quality pass, usability usable; tokens in 912272 / out 4868; steps 4; tool calls 38; reads beyond packet 3.
- complete — quality pass, usability usable; tokens in 857081 / out 4965; steps 4; tool calls 38; reads beyond packet 3.
- complete — quality pass, usability usable; tokens in 917959 / out 4925; steps 4; tool calls 40; reads beyond packet 4.

### flow-docs-survey — g-agent

- complete — quality pass, usability usable; tokens in 973443 / out 5278; steps 4; tool calls 36; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 1034917 / out 5700; steps 4; tool calls 38; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 975882 / out 5287; steps 4; tool calls 36; reads beyond packet 0.

### flow-docs-survey — g-agent-terse

- complete — quality pass, usability usable; tokens in 879883 / out 4079; steps 4; tool calls 34; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 973260 / out 4547; steps 4; tool calls 36; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 854472 / out 4233; steps 4; tool calls 32; reads beyond packet 0.

### flow-docs-survey — g-off (G: disabled)

- complete — quality pass, usability usable; tokens in 783741 / out 3871; steps 4; tool calls 34; reads beyond packet 4.
- complete — quality pass, usability usable; tokens in 788533 / out 4221; steps 4; tool calls 38; reads beyond packet 5.
- complete — quality pass, usability usable; tokens in 771748 / out 3998; steps 4; tool calls 30; reads beyond packet 5.

### flow-docs-survey — no-packet (G: no-packet)

- complete — quality pass, usability usable; tokens in 724536 / out 3828; steps 3; tool calls 34; reads beyond packet 4.
- complete — quality pass, usability usable; tokens in 730245 / out 3928; steps 3; tool calls 28; reads beyond packet 5.
- complete — quality pass, usability usable; tokens in 894363 / out 3850; steps 3; tool calls 40; reads beyond packet 5.

### flow-docs-survey — p-off

- complete — quality pass, usability usable; tokens in 777601 / out 4426; steps 4; tool calls 30; reads beyond packet 5.
- complete — quality pass, usability usable; tokens in 744505 / out 4139; steps 4; tool calls 28; reads beyond packet 3.
- complete — quality pass, usability usable; tokens in 899105 / out 4921; steps 4; tool calls 38; reads beyond packet 3.

### flow-docs-survey — pick

- failed — quality unproved, usability unusable; tokens unmeasured (see notes); steps None; tool calls None; reads beyond packet None.
- failed — quality unproved, usability unusable; tokens unmeasured (see notes); steps None; tool calls None; reads beyond packet None.
- failed — quality unproved, usability unusable; tokens unmeasured (see notes); steps None; tool calls None; reads beyond packet None.

### flow-docs-survey — session-plan (G: session-plan)

- complete — quality pass, usability usable; tokens in 744322 / out 5620; steps 3; tool calls 28; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 627903 / out 4365; steps 3; tool calls 24; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 865116 / out 5108; steps 3; tool calls 42; reads beyond packet 0.

### flow-docs-survey — u-off

- complete — quality pass, usability usable; tokens in 681961 / out 3756; steps 4; tool calls 32; reads beyond packet 4.
- complete — quality pass, usability usable; tokens in 890486 / out 3726; steps 4; tool calls 38; reads beyond packet 3.
- complete — quality pass, usability usable; tokens in 681153 / out 3876; steps 4; tool calls 30; reads beyond packet 3.

### flow-docs-survey — u-terse

- complete — quality pass, usability usable; tokens in 1060191 / out 4513; steps 4; tool calls 44; reads beyond packet 3.
- complete — quality pass, usability usable; tokens in 959914 / out 4625; steps 4; tool calls 42; reads beyond packet 3.
- complete — quality pass, usability usable; tokens in 960053 / out 4209; steps 4; tool calls 40; reads beyond packet 2.

### flow-feature-ledger — control

- complete — quality pass, usability usable; tokens in 669761 / out 3055; steps 4; tool calls 26; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 670299 / out 3431; steps 4; tool calls 26; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 651419 / out 3242; steps 4; tool calls 26; reads beyond packet 2.

### flow-feature-ledger — full (G: gameright-flow)

- complete — quality pass, usability usable; tokens in 893811 / out 3997; steps 4; tool calls 34; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 892010 / out 4249; steps 4; tool calls 32; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 822432 / out 3403; steps 4; tool calls 30; reads beyond packet 1.

### flow-feature-ledger — g-agent

- complete — quality pass, usability usable; tokens in 982255 / out 5991; steps 4; tool calls 46; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 907195 / out 4956; steps 4; tool calls 34; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 913144 / out 4954; steps 4; tool calls 34; reads beyond packet 0.

### flow-feature-ledger — g-agent-terse

- complete — quality pass, usability usable; tokens in 968880 / out 4784; steps 4; tool calls 36; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 906805 / out 4695; steps 4; tool calls 32; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 961377 / out 4624; steps 4; tool calls 34; reads beyond packet 0.

### flow-feature-ledger — g-off (G: disabled)

- complete — quality pass, usability usable; tokens in 887789 / out 4103; steps 4; tool calls 32; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 708088 / out 3453; steps 4; tool calls 28; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 834899 / out 4191; steps 4; tool calls 32; reads beyond packet 2.

### flow-feature-ledger — no-packet (G: no-packet)

- complete — quality pass, usability usable; tokens in 613308 / out 3093; steps 3; tool calls 24; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 721828 / out 3558; steps 3; tool calls 28; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 614050 / out 3243; steps 3; tool calls 24; reads beyond packet 2.

### flow-feature-ledger — p-off

- complete — quality pass, usability usable; tokens in 735217 / out 3765; steps 4; tool calls 28; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 923735 / out 5056; steps 4; tool calls 34; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 1116002 / out 5131; steps 4; tool calls 40; reads beyond packet 2.

### flow-feature-ledger — pick

- failed — quality unproved, usability unusable; tokens unmeasured (see notes); steps None; tool calls None; reads beyond packet None.
- failed — quality unproved, usability unusable; tokens unmeasured (see notes); steps None; tool calls None; reads beyond packet None.
- failed — quality unproved, usability unusable; tokens unmeasured (see notes); steps None; tool calls None; reads beyond packet None.

### flow-feature-ledger — session-plan (G: session-plan)

- complete — quality pass, usability usable; tokens in 855641 / out 4631; steps 3; tool calls 36; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 740268 / out 4842; steps 3; tool calls 38; reads beyond packet 0.
- complete — quality pass, usability usable; tokens in 958891 / out 5860; steps 3; tool calls 44; reads beyond packet 0.

### flow-feature-ledger — u-off

- complete — quality pass, usability usable; tokens in 728316 / out 3228; steps 4; tool calls 26; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 771623 / out 3881; steps 4; tool calls 30; reads beyond packet 2.
- complete — quality pass, usability usable; tokens in 660386 / out 3054; steps 4; tool calls 26; reads beyond packet 1.

### flow-feature-ledger — u-terse

- complete — quality pass, usability usable; tokens in 896100 / out 3780; steps 4; tool calls 32; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 945233 / out 3580; steps 4; tool calls 36; reads beyond packet 1.
- complete — quality pass, usability usable; tokens in 905700 / out 4039; steps 4; tool calls 34; reads beyond packet 1.

## Unusable results (design §6)

- flow-bug-vault / batch-atomicity — arm pick: unusable: arm not built: the local gather-pick arm is the design's stretch item (consolidated design §7); the declaration's read names it and refuses it, so the cell records unusable/not-built as its first-class result
- flow-bug-vault / batch-atomicity — arm pick: unusable: arm not built: the local gather-pick arm is the design's stretch item (consolidated design §7); the declaration's read names it and refuses it, so the cell records unusable/not-built as its first-class result
- flow-bug-vault / batch-atomicity — arm pick: unusable: arm not built: the local gather-pick arm is the design's stretch item (consolidated design §7); the declaration's read names it and refuses it, so the cell records unusable/not-built as its first-class result
- flow-feature-ledger / account-freezing — arm pick: unusable: arm not built: the local gather-pick arm is the design's stretch item (consolidated design §7); the declaration's read names it and refuses it, so the cell records unusable/not-built as its first-class result
- flow-feature-ledger / account-freezing — arm pick: unusable: arm not built: the local gather-pick arm is the design's stretch item (consolidated design §7); the declaration's read names it and refuses it, so the cell records unusable/not-built as its first-class result
- flow-feature-ledger / account-freezing — arm pick: unusable: arm not built: the local gather-pick arm is the design's stretch item (consolidated design §7); the declaration's read names it and refuses it, so the cell records unusable/not-built as its first-class result
- flow-docs-survey / map-and-document-report — arm pick: unusable: arm not built: the local gather-pick arm is the design's stretch item (consolidated design §7); the declaration's read names it and refuses it, so the cell records unusable/not-built as its first-class result
- flow-docs-survey / map-and-document-report — arm pick: unusable: arm not built: the local gather-pick arm is the design's stretch item (consolidated design §7); the declaration's read names it and refuses it, so the cell records unusable/not-built as its first-class result
- flow-docs-survey / map-and-document-report — arm pick: unusable: arm not built: the local gather-pick arm is the design's stretch item (consolidated design §7); the declaration's read names it and refuses it, so the cell records unusable/not-built as its first-class result
