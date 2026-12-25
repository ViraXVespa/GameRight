from __future__ import annotations


def _describe(fact: dict) -> str:
    """One judged run's identity, as the verdict
    names it: the job's name with its run and suite
    where the read carries them."""
    text = fact["name"]
    if fact.get("run_id") is not None:
        text += f" (run {fact['run_id']}"
        if fact.get("suite") is not None:
            text += f", suite {fact['suite']}"
        text += ")"
    elif fact.get("suite") is not None:
        text += f" (suite {fact['suite']})"
    return text


def _describe_loss(loss: dict) -> str:
    """One projection loss's identity, as the verdict
    names it: the run's name with its run and suite
    where the record carries them, else the record's
    place in the payload."""
    if loss.get("name"):
        text = loss["name"]
        if loss.get("run_id") is not None:
            text += f" (run {loss['run_id']}"
            if loss.get("suite") is not None:
                text += f", suite {loss['suite']}"
            text += ")"
        elif loss.get("suite") is not None:
            text += f" (suite {loss['suite']})"
        return text
    if loss.get("run_id") is not None:
        return f"the run record carrying run id {loss['run_id']}"
    return f"the run record at position {loss.get('position')}"


def _loss_line(loss: dict, head_sha: str | None) -> str:
    """One loss stated in plain words, with the
    reason it could not be attributed."""
    named = _describe_loss(loss)
    if loss["reason"] == "head-mismatch":
        return (
            f"PR verify: a run in the read was not judged — "
            f"{named} carries head_sha {loss['head_sha']}, where "
            f"the PR read's head stands {head_sha}: the two reads "
            f"cover different heads for this run. It is named as "
            f"a loss — not judged as this head's evidence, and "
            f"not dropped in silence."
        )
    if loss["reason"] == "unseparable":
        return (
            f"PR verify: a run in the read was not judged — "
            f"{named} carries no readable started_at, so the "
            f"cluster rule cannot place it beside the stamped "
            f"runs of its name. It is named as a loss — not "
            f"judged, and not dropped in silence."
        )
    if loss.get("name") is None and loss.get("run_id") is not None:
        detail = "carries no name — there is no check to attribute it to"
    elif loss.get("name") is None:
        detail = (
            "is not a check-run object — it carries no name, "
            "status or head to attribute"
        )
    else:
        detail = "could not be read as a check run"
    return (
        f"PR verify: a run record in the read was not judged — "
        f"{named} {detail}. It is named as a loss, never "
        f"fabricated into a verdict."
    )
