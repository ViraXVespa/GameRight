from __future__ import annotations
from datetime import datetime
from pathlib import Path
from gameright.core import contract, enginefact


JOB = "shots"


def _write_run_log(root: Path, log_dir: Path, lines: list[str], status: str, fields: dict,
                   engine_output: str | None = None) -> Path:
    """Append one run to the demo-layout run log under log_dir's job folder.

    The layout is the one ``gameright look summary`` reads: a stamped summary
    file plus a newest-first index.txt row, in ``<root>/_logs/shots/``
    by default (redirect with --log-dir, e.g. when the root is a
    read-only reference tree). When the caller hands over the run's
    full engine output, it is kept verbatim in a sibling
    <stamp>-<job>-engine.log and named in the body: the summary's
    lines are an extract (the SHOT protocol lines and the first
    errors), and a run whose engine said more than that — the game's
    own plain narration of its state, say — must not lose the rest
    (#389).
    """
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"{stamp}-{JOB}.txt"
    log_dir.mkdir(parents=True, exist_ok=True)
    shown = list(lines)
    if engine_output is not None:
        engine_name = f"{stamp}-{JOB}-engine.log"
        (log_dir / engine_name).write_text(engine_output, encoding="utf-8")
        shown.append(f"engine log: {engine_name} "
                     "(the run's full engine output, kept beside this log)")
    body = "\n".join(shown + [contract.format_result(status, **fields)]) + "\n"
    (log_dir / name).write_text(body, encoding="utf-8")
    index = log_dir / "index.txt"
    note = " ".join(f"{k}={v}" for k, v in fields.items() if k in ("band", "errors", "frames"))
    row = f"{stamp}\t{status}\t{name}\t{note}\n"
    old = ""
    if index.is_file():
        old = index.read_text(encoding="utf-8", errors="replace")
    head, _, rest = old.partition("\n")
    if head.startswith("#"):
        index.write_text(head + "\n" + row + rest, encoding="utf-8")
    else:
        index.write_text(row + old, encoding="utf-8")
    return log_dir / name


def _log_dir(ctx, root: Path) -> Path:
    arg = getattr(ctx.args, "log_dir", None)
    if arg:
        return Path(str(arg)).expanduser()
    return root / "_logs" / JOB
