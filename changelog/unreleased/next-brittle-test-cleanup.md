bump: patch
ship: no
kind: removed

Removed tests that cost upkeep without checking behaviour. The package guards and the core federation tests no longer pin the full list of command ids; they check that each package registers its own group. The command-coverage map, which a comment naming a command satisfied, is removed with `Command.coverage_reason`. A few signal assertions that only pinned wording or a constant are gone.
