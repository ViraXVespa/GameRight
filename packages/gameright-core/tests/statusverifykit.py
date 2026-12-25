import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







NOW = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)


ISSUE_URL = "https://github.com/ViraXVespa/GameRight/issues/526"


ISSUE_PATH = "repos/ViraXVespa/GameRight/issues/526"


PULL_URL = "https://github.com/ViraXVespa/GameRight/pull/530"


PULL_PATH = "repos/ViraXVespa/GameRight/pulls/530"


def fake_gh(bodies):
    def _fake(*args):
        return bodies.get(args[-1])

    return _fake


CLOSED_ISSUE_GH = fake_gh({ISSUE_PATH: {"state": "closed"}})


MERGED_PULL_GH = fake_gh(
    {PULL_PATH: {"state": "closed", "merged_at": "2026-12-13T18:25:00Z"}}
)


NO_GH = fake_gh({})


def claim_text(
    lead="The gate stands verified against the live registry.",
    *,
    substrate=None,
    evidence=None,
    provenance=None,
    figure=None,
    bold=False,
):
    lines = [f"- {lead}"]
    fields = [
        ("substrate", substrate),
        ("evidence", evidence),
        ("provenance", provenance),
        ("figure", figure),
    ]
    for key, value in fields:
        if value is None:
            continue
        label = f"**{key}:**" if bold else f"{key}:"
        lines.append(f"  {label} {value}")
    return "\n".join(lines) + "\n"


def rendered_issue_claim(**overrides):
    values = {
        "substrate": f"the board at {ISSUE_URL}",
        "evidence": "rendered",
        "provenance": "read through gh by the desk, 2026-12-13T21:00:00Z",
        "figure": "closed",
    }
    values.update(overrides)
    return claim_text(**values)
