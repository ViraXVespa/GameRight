import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core.statussource import (
    Read,
    parse_claims,
    run_source_check,
    source_check,
)






NOW = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)


def stub_fetch(mapping):
    """A fetch over a URL → Read table; an unstubbed
    URL is a read that never landed."""
    calls = []

    def fetch(url):
        calls.append(url)
        return mapping.get(url, Read(None, problem="no stub for the read"))

    fetch.calls = calls
    return fetch


def pypi_record(name, version):
    return Read(200, json.dumps({"info": {"name": name, "version": version}}))


class RunCase(unittest.TestCase):
    def run_claims(self, text, fetch=None, files=None):
        """(Found, section) for one claims file in a
        temporary tree, with any named files planted."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        for name, content in (files or {}).items():
            path = base / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        claims_path = base / "claims.txt"
        claims_path.write_text(text, encoding="utf-8")
        found, section = run_source_check(
            claims_path,
            fetch=fetch or stub_fetch({}),
            now=NOW,
        )
        return found, section, base
