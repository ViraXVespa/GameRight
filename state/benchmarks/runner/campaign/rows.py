from __future__ import annotations
import hashlib
import json
from datetime import date as date_cls
from pathlib import Path
from types import SimpleNamespace
import recordvalidate
from .paths import _REPO_ROOT


def _session_id(payload: dict):
    """The session the usage payload names, where it names one:
    the runtime's own identifier for the session the figures
    belong to (the row's agent_id). None when the payload carries
    none — the figures still derive; the row cannot."""
    session = payload.get("session")
    if isinstance(session, dict):
        for key in ("id", "sessionId", "session_id"):
            value = session.get(key)
            if isinstance(value, str) and value:
                return value
    for key in ("session_id", "sessionId"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _prompt_sha256(declaration: dict, subject: str, prompt: str):
    """The hash of the prompt that ran: the declaration's named
    hash for the letter where the campaign dispatched a variant,
    else the canonical prompt file's own hash, computed here —
    derived, never transcribed. (None, reason) when neither
    stands."""
    named = declaration.get("prompt_sha256")
    if isinstance(named, dict) and named.get(prompt):
        return named[prompt], None
    path = (_REPO_ROOT / "state" / "benchmarks" / "subjects" / subject
            / f"job-prompt-{prompt}.txt")
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest(), None
    return None, (f"no prompt hash on the record: the declaration "
                  f"names none for prompt {prompt} and the canonical "
                  f"prompt file {path} is not in this tree")


def _env_facts(declaration: dict, cell: dict, prompt_dir: Path):
    """The row's environment facts, from the arm's contract and
    the cell's check-env deposit. Returns (facts, blocker): the
    facts recordadd needs, or the reason no row can be built."""
    facts = {}
    godot = declaration.get("env_godot")
    if not godot:
        return None, ("the declaration names no env_godot — the "
                      "host's reported Godot version is a recorded "
                      "fact on every row, and the record shows none "
                      "for this campaign")
    facts["env_godot"] = godot
    if cell["arm"] == "without":
        # The without arm's contract is a verified absence; there
        # is no attach to evidence and no deposit to read.
        facts["env_cli"] = "absent"
        facts["env_mcp"] = "absent"
        return facts, None
    facts["env_cli"] = "present"
    deposit = prompt_dir / f"run-{cell['run']}.check-env.json"
    if not deposit.is_file():
        return None, (f"no check-env evidence deposited for this "
                      f"with-arm cell ({deposit.name}) — a verified "
                      f"row is evidenced, not asserted")
    try:
        bundle = json.loads(deposit.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, (f"the check-env deposit {deposit.name} is not "
                      f"readable JSON ({exc}) — the row's verified "
                      f"environment cannot be evidenced from it")
    if not isinstance(bundle, dict) or not bundle.get("mechanism"):
        return None, (f"the check-env deposit {deposit.name} names "
                      f"no attach mechanism — it is not the evidence "
                      f"bundle check-env prints")
    facts["env_mcp"] = "verified"
    facts["env_mcp_mechanism"] = bundle["mechanism"]
    facts["env_mcp_evidence"] = json.dumps(bundle, sort_keys=True)
    return facts, None


def _row_namespace(declaration: dict, cell: dict, figures: dict,
                   verdict: str, env_facts: dict, sha: str,
                   note: str | None,
                   isolation: str | None = None,
                   isolation_reason: str | None = None
                   ) -> SimpleNamespace:
    """The recorder's argument shape, built entirely from the
    record: declaration, cell, usage figures, the scorer's
    verdict, the environment facts. Fields the record does not
    carry (tool calls, duration) record as null through the
    recorder's own doctrine — never invented numbers."""
    return SimpleNamespace(
        kind="run",
        subject=declaration["subject"],
        tier=None,
        arm=cell["arm"],
        battery=cell.get("battery"),
        run=cell["run"],
        prompt=cell["prompt"],
        agent_id=figures.get("agent_id"),
        model=figures.get("model"),
        input_tokens=figures["input_tokens"],
        output_tokens=figures["output_tokens"],
        total_tokens=figures["total_tokens"],
        tool_calls=None,
        turns=figures.get("turns"),
        duration_seconds=None,
        success=verdict,
        gameright_version=declaration["gameright_version"],
        env_godot=env_facts["env_godot"],
        instrument=figures["instrument"],
        prompt_sha256=sha,
        env_cli=env_facts["env_cli"],
        env_mcp=env_facts["env_mcp"],
        env_mcp_mechanism=env_facts.get("env_mcp_mechanism"),
        env_mcp_evidence=env_facts.get("env_mcp_evidence"),
        isolation=isolation,
        isolation_reason=isolation_reason,
        drift="none",
        date=declaration.get("date") or date_cls.today().isoformat(),
        notes=note or "",
    )


def _already_recorded(rows_path: Path, declaration: dict,
                      cell: dict, figures: dict) -> bool:
    """A row for this cell (subject, arm, prompt, run, session)
    already stands in the rows file — the derivation appends each
    cell's row once, however often it is re-run."""
    if not rows_path.is_file() or not figures.get("agent_id"):
        return False
    for row in recordvalidate.load_rows(rows_path):
        if (row.get("kind") == "run"
                and row.get("subject") == declaration["subject"]
                and row.get("arm") == cell["arm"]
                and row.get("prompt") == cell["prompt"]
                and row.get("run") == cell["run"]
                and row.get("agent_id") == figures["agent_id"]):
            return True
    return False
