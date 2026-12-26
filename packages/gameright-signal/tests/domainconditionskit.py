from __future__ import annotations
import os


DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test"))
