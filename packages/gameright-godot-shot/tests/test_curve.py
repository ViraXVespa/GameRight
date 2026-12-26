"""shot curve: the demo's perf curve, generalized through a config."""
from __future__ import annotations

import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gameright.core.cli import main

RUNS = [
    {"end_cond": "death", "duration": 100, "dmg_taken": 50, "cycle": 0, "start_weapon": "axe",
     "floors": [{"n": 1, "dt": 40, "dmg_taken": 10, "deaths": 0}, {"n": 2, "dt": 60, "dmg_taken": 40, "deaths": 1}],
     "gear": [{"slot": "weapon", "ilvl": 3, "affixes": [{"id": "dmg"}]}], "kill_delta": {"1": 4}, "death_delta": 1},
    {"end_cond": "win", "duration": 200, "dmg_taken": 20, "cycle": 0, "start_weapon": "bow", "deepest": 3,
     "gear": [{"slot": "weapon", "ilvl": 5, "affixes": [{"id": "luck"}]}]},
]


def _fixture(root: Path, db_name: str = "play.sqlite") -> Path:
    conn = sqlite3.connect(root / db_name)
    conn.execute("create table runs (run_id text, body text)")
    for i, row in enumerate(RUNS):
        conn.execute("insert into runs values (?, ?)", (str(i), json.dumps(row)))
    conn.commit()
    conn.close()
    cfg = root / "curve.json"
    cfg.write_text(json.dumps({"db": db_name, "table": "runs", "body_column": "body",
                               "weapon_skills": {"axe": "axe_skill"}, "combat_stats": ["dmg"]}), encoding="utf-8")
    return cfg


def _run(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


class Curve(unittest.TestCase):
    def test_slices_from_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _fixture(Path(tmp))
            code, out = _run("shot", "curve", "--config", str(cfg))
            self.assertEqual(code, 0, out)
            self.assertIn("0 2 1 1.000 60.000 40.000", out)
            self.assertIn("axe_skill 3 1 1.000", out)
            self.assertIn("dmg 3 1 1.000", out)
            self.assertNotIn("luck", out)
            self.assertIn("RESULT PASS runs=2", out)

    def test_db_flag_overrides_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _fixture(Path(tmp), "other.sqlite")
            code, out = _run("shot", "curve", "--config", str(cfg), "--db", str(Path(tmp) / "other.sqlite"))
            self.assertEqual(code, 0, out)

    def test_missing_config_or_db_fails_plainly(self) -> None:
        code, out = _run("shot", "curve")
        self.assertNotEqual(code, 0)
        self.assertIn("no curve config named", out)
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _fixture(Path(tmp))
            code, out = _run("shot", "curve", "--config", str(cfg), "--db", str(Path(tmp) / "gone.sqlite"))
            self.assertNotEqual(code, 0)
            self.assertIn("playtest db not found", out)
            code, out = _run("shot", "curve", "--config", str(Path(tmp) / "none.json"))
            self.assertIn("curve config not found", out)


if __name__ == "__main__":
    unittest.main()
