"""Shared found-machinery tests: the routes.yaml subset parser, the
jobs-shape check its consumers share, and the git/gh runner
contracts (issue #288)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))



