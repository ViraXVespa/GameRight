"""Journal properties, over both stores: append-only shape, chain
integrity, concurrent ingress, dead letters."""

from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.journal_jsonl import JsonlJournal  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402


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


@pytest.fixture(params=["sqlite", "jsonl"])
def journal(request, tmp_path):
    if request.param == "sqlite":
        store = SqliteJournal(tmp_path / "journal.db")
    else:
        store = JsonlJournal(tmp_path / "journal.jsonl")
    yield store
    store.close()


def test_append_read_tail_count(journal):
    seqs = [journal.append(event(i)).seq for i in range(5)]
    assert seqs == [1, 2, 3, 4, 5]
    assert journal.count() == 5
    read = journal.read(from_seq=3)
    assert [seq for seq, _ in read.events] == [3, 4, 5]
    assert [seq for seq, _ in journal.tail(2).events] == [4, 5]
    assert read.dead_letters == []


def test_chain_verify_and_tamper_evidence(journal, tmp_path):
    for i in range(4):
        journal.append(event(i))
    assert journal.verify().ok
    journal.close()
    # Rewrite history: drop the second event's row/line entirely.
    if isinstance(journal, SqliteJournal):
        import sqlite3

        db = sqlite3.connect(str(tmp_path / "journal.db"))
        db.execute("DELETE FROM events WHERE seq = 2")
        db.commit()
        db.close()
        reopened = SqliteJournal(tmp_path / "journal.db")
    else:
        lines = (tmp_path / "journal.jsonl").read_text(encoding="utf-8").splitlines()
        (tmp_path / "journal.jsonl").write_text("\n".join([lines[0]] + lines[2:]) + "\n", encoding="utf-8")
        reopened = JsonlJournal(tmp_path / "journal.jsonl")
    verdict = reopened.verify()
    assert not verdict.ok and verdict.first_bad_seq is not None
    reopened.close()


def test_append_is_idempotent_on_the_dedupe_key(journal):
    # The desk's ruling: duplicate delivery is normal traffic in a
    # two-intake-path design — append reports it, never raises, and
    # the journal carries the movement once.
    first = journal.append(event(1))
    again = journal.append(event(1))  # the same source movement, second path
    assert first.inserted and first.seq == 1
    assert not again.inserted and again.seq == 1
    assert journal.count() == 1
    assert journal.verify().ok


def test_no_update_or_delete_surface(journal):
    for name in ("update", "delete", "remove", "edit", "truncate"):
        assert not hasattr(journal, name), f"journal grew a {name} method — it is append-only"


def test_concurrent_ingress_no_event_lost(journal):
    # Suite item 10's journal half: two ingress points appending at
    # once — every published event is journaled exactly once, the
    # sequences are a clean 1..2N, and the chain still verifies.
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


def test_token_store_hashes_at_rest(tmp_path):
    store = TokenStore(tmp_path / "tokens.json")
    token = store.issue("grok-build")
    assert store.verify(token) == "grok-build"
    assert store.verify("not-the-token") is None
    raw = (tmp_path / "tokens.json").read_text(encoding="utf-8")
    assert token not in raw  # only the hash is stored
    assert store.revoke("grok-build")
    assert store.verify(token) is None
