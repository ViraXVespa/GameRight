from __future__ import annotations


def _conjunction(
    check_state: str, mergeable: str, losses: list, lines: list[str],
) -> tuple[str, str]:
    # The conjunction. Losses bar the pass outright:
    # a verdict computed over a partial read does not
    # certify, however green the judged half stands.
    if check_state == "green" and mergeable == "mergeable" and not losses:
        state = "mergeable"
        lines.append(
            "PR verify: MERGEABLE — settled green and mergeable; "
            "the merge may be made on this read."
        )
        status = "PASS"
    elif mergeable == "conflicting":
        state = "conflicting"
        lines.append(
            "PR verify: NOT MERGEABLE — the branch conflicts; "
            "resolve on the branch (merge the base in, regenerate "
            "what the tree generates, re-verify on fresh reads), "
            "never merge around it."
        )
        status = "FAIL"
    elif mergeable == "draft":
        state = "draft"
        lines.append("PR verify: NOT MERGEABLE — the PR is a draft.")
        status = "FAIL"
    elif losses:
        state = "partial-read"
        lines.append(
            "PR verify: NOT MERGEABLE — the check read was "
            "partial: run(s) in the payload could not be "
            "attributed, named above as losses, so this verdict "
            "certifies no half of the read; re-read the check "
            "state for the PR's head through get_check_runs "
            "and re-run."
        )
        status = "FAIL"
    elif check_state == "empty" and mergeable != "conflicting":
        state = "empty-read"
        lines.append(
            "PR verify: NOT MERGEABLE — the empty read concludes "
            "nothing; re-read the check state and re-run before "
            "concluding anything."
        )
        status = "FAIL"
    elif mergeable == "unread":
        state = "unverified"
        lines.append(
            "PR verify: NOT MERGEABLE — mergeability was never "
            "read; hand the PR read (--pr-read) and re-run."
        )
        status = "FAIL"
    elif check_state == "unsettled":
        state = "unsettled"
        lines.append(
            "PR verify: NOT MERGEABLE YET — the standing runs "
            "have not settled; the wait is the verdict."
        )
        status = "FAIL"
    elif check_state == "red":
        state = "red"
        lines.append(
            "PR verify: NOT MERGEABLE — the settled runs stand "
            "red, named above."
        )
        status = "FAIL"
    else:
        state = "unverified"
        lines.append(
            "PR verify: NOT MERGEABLE — a half of the verdict "
            "stands uncertified, named above; re-read and re-run."
        )
        status = "FAIL"
    return state, status
