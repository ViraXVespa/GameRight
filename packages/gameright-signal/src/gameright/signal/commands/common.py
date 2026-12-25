from __future__ import annotations
from gameright.core.found import Found
from ..journal import open_journal
from ..setup import (
    ONE_TOKEN_REASON, SETUP_STEPS, guided_root, load_deployment, run_setup,
)


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _split(value: str | None) -> list[str]:
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def _journal_for(ctx) -> tuple[object, dict]:
    """Resolve the deployment/journal arguments every read command
    shares. Returns (journal, config)."""
    deployment = getattr(ctx.args, "deployment", None)
    config: dict = {}
    if deployment:
        config = load_deployment(deployment)
        journal_ref = config.get("journal")
        if not journal_ref:
            # A domain-declared deployment declares no
            # journal (GR #1837): the journal commands
            # refuse it in plain words rather than reach
            # for a key that does not stand.
            raise ValueError(
                "this deployment declares no journal — it stands "
                "on the domain layer; its database is read by "
                "the domain commands")
        return open_journal(journal_ref), config
    journal_path = getattr(ctx.args, "journal", None)
    if not journal_path:
        raise ValueError("name a deployment (--deployment DIR) or a journal (--journal PATH)")
    return open_journal(journal_path), config
