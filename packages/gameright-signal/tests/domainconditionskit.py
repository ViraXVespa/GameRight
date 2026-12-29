from __future__ import annotations
import os

from domainscratchkit import scratch_dsn


DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


def _scratch_dsn() -> str:
    return scratch_dsn(DSN, "gr_conditions_test")
