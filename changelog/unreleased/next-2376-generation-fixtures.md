bump: patch
ship: no
kind: fixed

The commit-render and generate-all tests write their fixtures with LF line endings, so their recorded sizes hold on Windows (issue #2376).
