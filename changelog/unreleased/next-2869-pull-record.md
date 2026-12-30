bump: patch
ship: yes
kind: fixed

The landing leg (issue #2869) reads each landing's record from the pulls endpoint — the pull request's own record form — instead of the issues endpoint. The issues form of a pull request's number states no merge commit sha (null at the top level and under its nested pull_request alike, read firsthand), so the entries the leg wrote from it stood with the sha blank; PR #2855's three entries, written in the leg's first linking cycle, carry that blank as their record. The link itself stood whole in every case; entries written from this form carry the sha the board's record states.
