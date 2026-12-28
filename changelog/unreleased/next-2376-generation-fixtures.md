bump: patch
ship: yes
kind: fixed

Size baselines and their records are written with LF line endings, and the commit-render and generate-all tests write their fixtures the same way, so generated baselines verify on Windows (issue #2376).
