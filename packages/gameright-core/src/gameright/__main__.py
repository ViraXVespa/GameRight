"""Allow `python -m gameright` as an alternative to the `gameright` script."""
import sys

from gameright.core.cli import main

sys.exit(main())
