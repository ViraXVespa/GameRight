TEXT = """Corpus population at initialization (GR #1772): the
GitHub ingress's initialization act.

The Author's direction, verbatim (2026-12-22): "Should
probably be incorporated into GameRight for signal
server initialization." The thing she means is the
one-pass corpus pull the house ran that night on her
approval — a repository's full issue corpus in a single
pass over two paginated endpoints, held locally with a
manifest — and this module is that pull as a shipped
capability: at a signal server's initialization, the
corpus populates the domain tables once, and from that
act on the signals keep them current.

**The charter is the boundary law's two cases.** The
GitHub boundary (GR #1722, the write side's statement of
it) holds outbound querying to exactly two cases —
populating a new server, and catching up after an
outage — and this module is those two cases given a
standing form, and nothing else: no writer here answers
a question, no schedule repeats the pull, and after
initialization currency is the signals' alone. The
per-question query is the anti-pattern the ruling
names; the pull's whole shape is its opposite — two
endpoints, paginated whole, one pass.

**The pull.** Two endpoints, as the specimen pulled
them: the repository's issues in all states (pull
requests among them, as that endpoint carries them) and
the repository's issue comments whole — and, since GR
#1883, the repository's design documents beside them,
one contents request each: the status packet's db read
draws the roadmap and the door counts from those rows,
and a population that landed no documents would stand
the new server's read unable to answer. The fetcher is a
seam (:class:`CorpusFetcher`): the shipped form
(:class:`GhCorpusFetcher`) reads through the house's
standing ``gh`` access, page by page; a test's fetcher
serves a recorded corpus and records the requests it
was handed, so the pull's request shape — the two
endpoints' pages and nothing else — is a provable fact,
not a reading of the code. One change from the specimen
stands deliberate: the specimen pulled with
``gh api --paginate``, whose output merges the pages
into a single array per endpoint, so the page count —
the pull's cost in requests — is unobservable in its
own output (the specimen's ~53 pages were arithmetic
from the totals, and its ~10-call counter delta was
never checked against them). The shipped fetcher
requests each page itself, so every request it issues
is a counted fact of the act itself — and the pages are
walked by the answers' Link headers, not by page
numbers the fetcher constructs: the page-parameter
form this build first shipped (GR #1772) is refused by
GitHub once a dataset passes its threshold (HTTP 422 at
GameRight's eleventh issues page, the refusal naming
cursor-based pagination as the form; GR #1801), so the
walk follows each answer's Link header — the server's
own statement of where the next page stands — and
issues that request explicitly, counted like every
other. The header's stated form differs by endpoint
(the issues endpoint names an ``after`` cursor; the
comments endpoint names the next page's URL whole),
and the walk takes each as stated.

**The landing is the write side's own forms.** Nothing
here writes a domain row by a path of its own: each
corpus record lands as the delivery the ingress would
have received for it, judged by
``domainwrite.DomainWriter`` — a plain issue as an
``issues`` delivery, a pull request as a
``pull_request`` delivery, and every comment, in the
order it was made, as an ``issue_comment`` delivery
against its issue's corpus record. So the population
stands in the tables exactly as the signals would have
stood it: issues and pull_requests on their natural
keys, labels as the records state them, and the
relations the payloads carry — the claim movements the
comments carry, taken and released in their own order
under the one derivation that judges both layers. A
comment whose issue stands outside the pulled corpus
lands nothing and is counted, never guessed at. The
notices the writer fires at each commit are the
design's own: at a fresh server's initialization no
listener stands yet, and a catch-up's notices wake the
standing consumers to re-read, which is what a notice
is for.

"""
