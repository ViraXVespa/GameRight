"""Allow `python -m wdbtools` as an alternative to the `wdb` script."""
import sys

from gameright.core.cli import main

sys.exit(main())
