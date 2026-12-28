bump: patch
ship: yes
kind: fixed

`gameright prove release` exports a preset in the format that preset writes, and `gameright ship export` accepts a macOS `.app` bundle (issue #2369). The ship tests lay their export-template fixtures in the platform's own location (issue #2371).
