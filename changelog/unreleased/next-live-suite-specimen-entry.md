bump: patch
ship: yes
kind: fixed

The live suite's wiring leg opens its specimen PR through its own route, and that route never received the changelog protocol's treatment (GR #3035 covered seat submissions through pr-submit): run 20270101-203755's specimen, PR #3117, opened with no changelog entry and settled red on the classify gate — the gate doing its job, the opening route the defect. The opening act now supplies the entry itself, in pr-submit's form: the run's completed next-<slug>.md, written by a named act of the suite's machinery (one definition for the leg at its opening and for any later supply to a standing specimen), committed with the run's record, and the changelog family's check run over the specimen change before the PR opens — a red check fails the leg with no PR opened, rather than a red PR standing for a reader to find. The standing specimen's entry is supplied through the same machinery, and its red clears on the board in this course's act.
