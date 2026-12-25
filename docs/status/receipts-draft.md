## Drafting the batch: `gameright status receipts-draft`

The check above verifies a batch the desk composed by
hand; this command drafts the batch's mechanical
skeleton so the hand composes only the gloss. For the
window it is handed — `--window` to `--until`, both
inclusive, `--window` a desk's last successful send,
exactly the span the batch answers for — over the
board(s) named with `--repo`, the draft enumerates
the window's merges from the board and prints one
block per landing: the PR number in the checkable
form, the merge sha, the linked issue and the state
the board states for it, the branch standing or
deleted, and the final head's check counts. The
counts come from the check-runs read for the head sha
— the payload of the connector's `get_check_runs`,
stated per check name over the runs standing at
that name's latest start (every run in the newest
cluster, so duplicate names across workflow families
at one start second are each read), counted success /
skipped / failed / outstanding. The legacy combined
status is never consulted.

The skeleton passes receipts-check by construction
on its mechanical fields: the completeness derivation
runs over the same enumeration the draft prints, and
the skeleton's lines are shaped so the passage is
mechanical — every merge named in PR form in its own
block, and no line carrying merge vocabulary without
its number, the outcome slots and the framing
carrying none at all. The outcome lines stand as
marked slots: what each landing means — the outcome
narration, the named follow-ups, the wording of
cross-repo references — stays the desk's. The tool
owns enumeration, counts, shas and form; it writes no
claim about the work. A per-merge read that fails
(the linked issues, the check-runs) stands on its
block as a named gap, never as an invented field; a
board that cannot be read drafts nothing and the run
fails, as the check never calls a batch complete over
an unread board. The run writes nothing — the
skeleton is its printed output, for the desk to write
its gloss into.
