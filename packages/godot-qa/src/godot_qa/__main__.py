"""`python -m godot_qa ...` — the same entry as the `godot-qa` script."""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
