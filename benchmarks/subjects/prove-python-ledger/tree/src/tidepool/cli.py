"""The tidepool command line: register pools, record samples,
print the survey report."""
from __future__ import annotations

import sys

from .pool import PoolRegistry
from .samples import SampleLog

USAGE = "usage: tidepool (register <pool> <location> | report)"


def main(argv: list[str], registry: PoolRegistry, log: SampleLog,
         out=sys.stdout) -> int:
    """Run one command. Exit codes: 0 ok, 2 usage error — a caller
    scripting the survey relies on the 2 to catch its own mistakes.
    """
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    command, rest = argv[0], argv[1:]
    if command == "register" and len(rest) == 2:
        registry.register(rest[0], rest[1])
        print(f"registered {rest[0]}", file=out)
        return 0
    if command == "report" and not rest:
        for name in registry.names():
            print(f"{name}: {registry.location(name)}", file=out)
        print(f"total counted: {log.total()}", file=out)
        return 0
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:], PoolRegistry(), SampleLog()))
