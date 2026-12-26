from __future__ import annotations
import json


def _log_record(log, record: dict) -> None:
    if log is not None:
        log.write(json.dumps(record, sort_keys=True) + "\n")
        log.flush()
