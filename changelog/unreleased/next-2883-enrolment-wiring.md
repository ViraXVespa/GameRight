bump: minor
ship: yes
kind: fixed

The enrolment derivation is wired into the Monitor cycle (GR #2883): each cycle the Monitor runners run now closes with the enrolment pass through the domain sink — the registry baseline and the store leg for each store standing on the cycle's host — so surface_enrolments stands whole from the deployment's own cycles instead of a hand-run, a second cycle lands nothing twice, and a pass failure states itself in the runner's log while the cycle's movements stand.
