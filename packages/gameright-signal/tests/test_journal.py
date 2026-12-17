"""Journal properties, over both stores: append-only shape, chain
integrity, concurrent ingress, dead letters.

The suite in unittest form — CI's suites run unittest discovery
in a plain interpreter, the house's standing form. The two
stores are exercised by looping the kinds inside each test (the
parametrized-fixture shape, carried in unittest terms).
"""

from __future__ import annotations

import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.journal_jsonl import JsonlJournal  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

KINDS = ("sqlite", "jsonl")


def event(i: int, ingress: str = "test"):
    return make_event(
        "issue.updated",
        occurred_at=2000.0 + i,
        observed_at=2000.0 + i,
        provenance="reported",
        source_key=f"test:{ingress}:{i}",
        source_record={"i": i},
        ingress=ingress,
        repo="ViraXVespa/GameRight",
        summary=f"event {i}",
    )


class JournalTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def _open(self, kind: str, name: str = "journal"):
        root = self.tmp_path / f"{name}-{kind}"
        root.mkdir(parents=True, exist_ok=True)
        if kind == "sqlite":
            return SqliteJournal(root / "journal.db"), root / "journal.db"
        return JsonlJournal(root / "journal.jsonl"), root / "journal.jsonl"

    def test_append_read_tail_count(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                journal, _path = self._open(kind)
                seqs = [journal.append(event(i)).seq for i in range(5)]
                assert seqs == [1, 2, 3, 4, 5]
                assert journal.count() == 5
                read = journal.read(from_seq=3)
                assert [seq for seq, _ in read.events] == [3, 4, 5]
                assert [seq for seq, _ in journal.tail(2).events] == [4, 5]
                assert read.dead_letters == []
                journal.close()

    def test_chain_verify_and_tamper_evidence(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                journal, path = self._open(kind, "tamper")
                for i in range(4):
                    journal.append(event(i))
                assert journal.verify().ok
                journal.close()
                # Rewrite history: drop the second event's row/line entirely.
                if kind == "sqlite":
                    import sqlite3

                    db = sqlite3.connect(str(path))
                    db.execute("DELETE FROM events WHERE seq = 2")
                    db.commit()
                    db.close()
                    reopened = SqliteJournal(path)
                else:
                    lines = path.read_text(encoding="utf-8").splitlines()
                    path.write_text("\n".join([lines[0]] + lines[2:]) + "\n", encoding="utf-8")
                    reopened = JsonlJournal(path)
                verdict = reopened.verify()
                assert not verdict.ok and verdict.first_bad_seq is not None
                reopened.close()

    def test_append_is_idempotent_on_the_dedupe_key(self):
        # The desk's ruling: duplicate delivery is normal traffic in a
        # two-intake-path design — append reports it, never raises, and
        # the journal carries the movement once.
        for kind in KINDS:
            with self.subTest(store=kind):
                journal, _path = self._open(kind, "idem")
                first = journal.append(event(1))
                again = journal.append(event(1))  # the same source movement, second path
                assert first.inserted and first.seq == 1
                assert not again.inserted and again.seq == 1
                assert journal.count() == 1
                assert journal.verify().ok
                journal.close()

    def test_no_update_or_delete_surface(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                journal, _path = self._open(kind, "surface")
                for name in ("update", "delete", "remove", "edit", "truncate"):
                    assert not hasattr(journal, name), f"journal grew a {name} method — it is append-only"
                journal.close()

    def test_concurrent_ingress_no_event_lost(self):
        # Suite item 10's journal half: two ingress points appending at
        # once through one journal instance — every published event is
        # journaled exactly once, the sequences are a clean 1..2N, and
        # the chain still verifies.
        for kind in KINDS:
            with self.subTest(store=kind):
                journal, _path = self._open(kind, "conc")
                per_ingress = 60

                def publish(ingress: str, offset: int):
                    for i in range(per_ingress):
                        journal.append(event(offset + i, ingress=ingress))

                threads = [
                    threading.Thread(target=publish, args=("ingress-a", 0)),
                    threading.Thread(target=publish, args=("ingress-b", 10_000)),
                ]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join()
                assert journal.count() == 2 * per_ingress
                seqs = [seq for seq, _ in journal.read().events]
                assert seqs == list(range(1, 2 * per_ingress + 1))
                keys = [ev.dedupe_key for _, ev in journal.read().events]
                assert len(set(keys)) == len(keys)
                assert journal.verify().ok
                journal.close()

    def test_token_store_hashes_at_rest(self):
        store = TokenStore(self.tmp_path / "tokens.json")
        token = store.issue("grok-build")
        assert store.verify(token) == "grok-build"
        assert store.verify("not-the-token") is None
        raw = (self.tmp_path / "tokens.json").read_text(encoding="utf-8")
        assert token not in raw  # only the hash is stored
        assert store.revoke("grok-build")
        assert store.verify(token) is None
