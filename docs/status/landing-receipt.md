## The landing receipt: `gameright status landing-receipt`

Where `pr-verify` judges handed reads, the landing
receipt (issue #1041) takes the reads itself and
assembles the standard landing report from them.
Every desk reports a landing in the same shape —
the PR's link, its verification, its CI state,
what still needs confirming — and gathered each
fact by hand, per receipt. The gathering is
determined entirely by the PR's record, so it is
mechanized: the command judges nothing of its own
and writes nothing, and the residue the facts do
not cover (a blocker, a collision, the prose
around them) stays the caller's.

The reads are `gh`'s — the fallback `pr-verify`
always named for what the connector's surface
does not cover. Per PR (`--pr NNN` with `--repo
OWNER/REPO`, or `--pr OWNER/REPO#NNN`, repeatable
for a set): the pull request itself (`gh api
repos/<repo>/pulls/<n>`, the same REST shape the
connector's `pull_request_read` returns); its
head's check runs (`.../commits/<head>/check-runs`,
the canonical `get_check_runs` shape, paged
whole); one read per issue the PR's record links;
and the head branch's standing on its home repo.

The issues a PR links are stated as the ones
its own record names, in the two forms the record
carries: a closing keyword beside a reference —
the phrases GitHub's parser acts on, read by the
body scan's grammar — and the standalone `Refs`
line, the convention that carries a reference
without closing it. Each linked issue's closure
state is read from its own read; on a merged PR,
an issue standing open earns the landing
verdict's own remedy beside it (auto-close can
miss; close it by hand, with the landing note).

The receipt's verification half is `pr-verify`'s
verdict over the same reads, printed in its own
words: the settled/green conjunction or the
landing, with contested clusters and projection
losses standing exactly as the verdict names
them — the receipt never re-derives a colour the
judge already derived. The branch line answers
the one read the verdict names as remaining:
standing, deleted (the read answers 404), or —
where the PR read carries no head repository —
deleted with the repository itself.

Every fact in the receipt traces to a read taken
in the run. A fact no read could settle is named
unsettled in the receipt, never smoothed over: a
check read that stops short of its own total
count, an issue read that could not be taken, a
branch read that answers neither standing nor
gone. A PR whose own read cannot be taken earns
no receipt — a plain-words refusal stands in its
place, and the run fails on it. Over MCP the
command classifies as a **read**.
