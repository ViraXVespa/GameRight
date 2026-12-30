from __future__ import annotations

"""- ``pull_request`` — the pull request row (title, state
  — ``merged`` where the delivery states the merge —
  and head), upserted on its natural key.
- ``check_run`` — the run's fact folded onto each
  standing pull request's ``checks`` jsonb under its
  (name, suite) slot: check name -> check suite ->
  state, conclusion, updated_at, the head the run ran
  on, its start, its suite, and its run id — the fold
  and its replacement rule stand in
  :mod:`.checks_fold` (GR #2593; GR #1899 — the
  verdict judges the set against the row's standing
  head, and a delivery moving that head turns the set
  over in the pull-request upsert). Its
  targets are derived from the delivery's own facts in
  two forms (GR #1852): the delivery's named targets,
  and the standing rows in its repository whose head
  is the run's ``head_sha`` — the named form is
  GitHub's association, computed against the PRs
  standing open, so it ends at a PR's close and a
  carriage keyed on it alone froze at the merge
  instant; the head form survives the merge, and a run
  settling after it lands on the row it belongs to.
  (The settlement derivation — a head's whole check set
  judged — is the journal path's; the domain row carries
  the per-run facts the verdict composition reads, and
  judging them is the read layer's act, GR #1767.)
- the staleness cure's derived entries (GR #2446):
  where a run's completion never landed, the verdict
  composition's bound names the fact stale and the
  serve re-reads the head live once; the re-read's
  facts land here, on the same ``checks`` carriage,
  stamped as derived entries with their ground — the
  record curing itself in the write side's own form,
  not in any reader.
- the fail reason's derived entry (GR #2864): where
  a settled red verdict's failing run states no
  reason in the record — the webhook carriage lands
  a run's name, state, and conclusion, never its
  annotations — the serve reads the run's annotations
  live once and the reason derived from them lands
  here, on the standing fact itself: every standing
  field preserved, ``reason`` and its derived ground
  beside them, in the slot the fact already stands
  in.
- the verdict lag's derived record (GR #2535):
  where a pull request's own carriage lags — its
  head never landed, its merge movement never
  landed behind a settled green, or no row stands
  at all — the verdict composition's bound names
  the lag and the serve re-reads the pull request
  live once; the re-read's record lands here,
  through the standing upsert in the record's own
  shape, guarded to the lagging shape the read
  judged — the record curing itself whole, on the
  staleness cure's form.
- a merged ``pull_request`` delivery — the landing's
  entries into verification (GR #1579): one
  ``issue_verifications`` row per card the record
  names, partial where its ``Partial:`` line stands,
  written by :mod:`.verifications` in the delivery's
  transaction.
- ``issue_dependencies`` — the blocked-by relation,
  written from the event itself: ``blocked_by_added``
  sets the blocked issue's ``blocked_by`` to the
  blocking issue's row (each upserted under its own
  repository — the blocking issue may stand in another),
  ``blocked_by_removed`` clears it where it names that
  blocker. No outbound query stands on this path: the
  relation arrives as a signal, which is the cure for
  the reconciler's per-issue polling — that polling was
  a subscription gap, not a platform limit (recorded on
  GR #1760's face).
"""
import json
from ..githubadapter import (
    CLAIM_LABEL,
    CLAIM_VIA_LABEL,
    AdapterConfig,
    iso_ts,
    parse_ts,
)
from .checks_fold import fold_derived, fold_run, suite_key, wrap_checks
from .documents import design_paths_changed, ensure_pull_request, remove_repo_document, upsert_repo_document
from .upsert import ensure_repository, upsert_pull_request


class GitHubPullWrites:
    def github_webhook(self, event_name: str, payload: dict, *,
                       config: AdapterConfig | None = None,
                       observed_at: float = 0.0) -> list[str]:
        """One webhook delivery, written: the domain rows
        the delivery's facts state, in one transaction.
        Returns the writes performed, by name — the
        caller's record of what the delivery moved.
        Deliveries outside the written families, and
        facts a delivery does not carry, write nothing
        and name that in the return."""
        config = config or AdapterConfig()
        handler = {
            "issues": self._gh_issues,
            "issue_comment": self._gh_issue_comment,
            "pull_request": self._gh_pull_request,
            "pull_request_review_comment": self._gh_review_comment,
            "check_run": self._gh_check_run,
            "issue_dependencies": self._gh_issue_dependencies,
            "sub_issues": self._gh_sub_issues,
            "push": self._gh_push,
        }.get(event_name)
        if handler is None:
            return []
        return self._transact(lambda: handler(config, payload, observed_at))

    def _gh_repo_id(self, payload: dict) -> tuple[str, int]:
        full = str((payload.get("repository") or {}).get("full_name", ""))
        return full, ensure_repository(self.db, full)

    def _gh_review_comment(self, config, payload, observed_at) -> list[str]:
        # No domain write, as the module head states: a
        # review comment is not state, and its claim form
        # would stand against a pull request, whose claim
        # is the assignment act's terrain.
        return []

    def _gh_pull_request(self, config, payload, observed_at) -> list[str]:
        repo, repo_id = self._gh_repo_id(payload)
        pr = payload["pull_request"]
        pr_id = upsert_pull_request(self.db, repo_id, pr)
        self._note("pull_requests", pr_id, f"{repo}#{pr['number']}")
        writes = ["pull_request.upsert"]
        if str(payload.get("action", "")) == "opened":
            writes.extend(self._wake_outside_pr(
                pr, repo, pr_id,
                principal=config.principal_login))
        if str(payload.get("action", "")) == "closed" \
                and pr.get("merged"):
            # The landing, observed (GR #1579): a
            # delivery stating a merge moves each
            # issue the pull request's record names
            # into verification — the entry written
            # here, in the delivery's own transaction,
            # because this path is the one every
            # landing crosses, the standing act's
            # merges and hand merges alike. What the
            # platform does with the issue at the same
            # merge (its own closing) is its ingress
            # fact beside this one; the layer's
            # derivation reads the entry, and closure
            # in it is the outcome's act, not this
            # delivery's.
            from . import verifications

            entries, _missed = verifications.enter_from_merge(
                self.db, repo_id, pr_id, pr.get("body"),
                merge_sha=str(
                    pr.get("merge_commit_sha") or ""))
            for entry in entries:
                self._note(
                    "issue_verifications", int(entry[0]),
                    f"{repo}#{pr['number']}")
                writes.append("verification.enter")
        return writes

    def land_derived_checks(self, repo: str, number: int,
                            runs: list[dict], head: str,
                            at: float) -> list[str]:
        """The staleness cure's write (GR #2446): the
        live re-read's facts for the runs the verdict
        composition read as stale, landed on the pull
        request row's ``checks`` as derived entries —
        the same fact shape the webhook carriage lands,
        stamped at the re-read's instant and carrying
        its ground in the fact's ``derived`` member, so
        the layer's record cures itself and every later
        verdict composes from the cured record instead
        of re-paying the lag. The row's head must still
        stand at the head the re-read read: a head that
        turned over in between takes no derived facts —
        its own deliveries carry its set. A run the
        re-read no longer names lands nothing for that
        name; nothing here fabricates a fact."""
        return self._transact(
            lambda: self._land_derived_checks(
                repo, number, runs, head, at))

    def _land_derived_checks(self, repo: str, number: int,
                             runs: list[dict], head: str,
                             at: float) -> list[str]:
        owner, _, name = repo.partition("/")
        row = self.db.execute(
            "SELECT p.id, p.head FROM pull_requests p"
            " JOIN repositories r ON r.id = p.repository_id"
            " WHERE r.owner = %s AND r.name = %s AND p.number = %s",
            (owner, name, number)).fetchone()
        if row is None or str(row[1] or "") != head:
            return []
        facts = [
            (str(run.get("name") or ""), {
                "state": str(run.get("status") or ""),
                "conclusion": run.get("conclusion"),
                "updated_at": iso_ts(at),
                "head_sha": head,
                "started_at": str(run.get("started_at") or ""),
                "suite": run.get("suite"),
                "run_id": run.get("id"),
                "derived": "staleness re-read",
            })
            for run in runs
            if str(run.get("name") or "")
        ]
        if not facts:
            return []
        pr_id = int(row[0])
        standing = self.db.execute(
            "SELECT checks FROM pull_requests WHERE id = %s",
            (pr_id,)).fetchone()
        checks = (standing[0] if standing else None) or {}
        for run_name, fact in facts:
            checks = fold_derived(checks, run_name, fact)
        self.db.execute(
            "UPDATE pull_requests SET checks = %s::jsonb"
            " WHERE id = %s",
            (json.dumps(checks), pr_id),
        )
        self._note("pull_requests", pr_id, f"{repo}#{number}")
        return ["pull_request.checks.derived"]

    def land_derived_check_reason(self, repo: str, number: int,
                                  run_name: str, suite,
                                  reason: str) -> list[str]:
        """The fail reason's landing (GR #2864): a red
        verdict's failing run, its reason derived live
        from the run's own annotations by the serve's
        cure, gains the reason on its standing fact —
        the same fact, every standing field preserved,
        with ``reason`` and its derived ground beside
        them. The landing writes the fact's own slot
        directly rather than through the fold: the
        fold's replacement rule guards a run's identity
        and settlement against an older run, and this
        landing moves neither — it restates the very
        fact standing in the slot, so no stamp is
        compared and no slot is adopted. A fact already
        carrying a reason, a name or slot the record
        does not hold, and a row the repo and number do
        not name each land nothing: the reason is the
        record's to state once, from its own run."""
        return self._transact(
            lambda: self._land_derived_check_reason(
                repo, number, run_name, suite, reason))

    def _land_derived_check_reason(self, repo: str, number: int,
                                   run_name: str, suite,
                                   reason: str) -> list[str]:
        owner, _, name = repo.partition("/")
        row = self.db.execute(
            "SELECT p.id FROM pull_requests p"
            " JOIN repositories r ON r.id = p.repository_id"
            " WHERE r.owner = %s AND r.name = %s AND p.number = %s",
            (owner, name, number)).fetchone()
        if row is None:
            return []
        pr_id = int(row[0])
        standing = self.db.execute(
            "SELECT checks FROM pull_requests WHERE id = %s",
            (pr_id,)).fetchone()
        checks = wrap_checks(
            (standing[0] if standing else None) or {})
        suites = checks.get(run_name)
        if not isinstance(suites, dict) or not suites:
            return []
        key = suite_key({"suite": suite})
        if key not in suites:
            if len(suites) != 1:
                return []
            key = next(iter(suites))
        fact = suites[key]
        if not isinstance(fact, dict) or str(
                fact.get("reason") or "").strip():
            return []
        suites[key] = {
            **fact,
            "reason": reason,
            "derived": "fail-reason re-read",
        }
        self.db.execute(
            "UPDATE pull_requests SET checks = %s::jsonb"
            " WHERE id = %s",
            (json.dumps(checks), pr_id),
        )
        self._note("pull_requests", pr_id, f"{repo}#{number}")
        return ["pull_request.checks.derived"]

    def land_derived_pull(self, repo: str, number: int,
                          record: dict, at: float) -> list[str]:
        """The verdict lag's cure write (GR #2535):
        the live re-read's record for a pull request
        whose row lags — headless past the bound,
        settled green standing open past it, or no
        row standing at all — landed through the
        standing upsert, in the record's own shape,
        so the layer's record cures itself and every
        later verdict composes from the cured record
        instead of re-paying the lag. The landing is
        guarded to the lagging shape the read judged:
        a row standing with its head carried and its
        state settled takes no derived write — its
        own deliveries carry it, and a derived write
        over it would be a second carriage of a fact
        that stands. A record naming another number
        lands nothing: nothing here fabricates a
        fact, and the record landed is the board's
        own word for the pull request the read
        named."""
        return self._transact(
            lambda: self._land_derived_pull(
                repo, number, record, at))

    def _land_derived_pull(self, repo: str, number: int,
                           record: dict, at: float) -> list[str]:
        if int(record.get("number") or 0) != int(number):
            return []
        owner, _, name = repo.partition("/")
        row = self.db.execute(
            "SELECT p.head, p.state FROM pull_requests p"
            " JOIN repositories r ON r.id = p.repository_id"
            " WHERE r.owner = %s AND r.name = %s AND p.number = %s",
            (owner, name, number)).fetchone()
        if row is not None and str(row[0] or "") != "" \
                and str(row[1] or "") != "open":
            return []
        repo_id = ensure_repository(self.db, repo)
        pr_id = upsert_pull_request(self.db, repo_id, record)
        self._note("pull_requests", pr_id, f"{repo}#{number}")
        return ["pull_request.derived"]

    def _gh_check_run(self, config, payload, observed_at) -> list[str]:
        run = payload.get("check_run") or {}
        name = str(run.get("name", ""))
        if not name:
            return []
        repo, repo_id = self._gh_repo_id(payload)
        head_sha = str(run.get("head_sha") or "")
        suite = run.get("check_suite")
        fact = {
            "state": str(run.get("status", "")),
            "conclusion": run.get("conclusion"),
            "updated_at": str(run.get("completed_at")
                              or run.get("started_at") or ""),
            # The run's own head, carried on the fact
            # (GR #1899): the verdict judges a row's
            # checks against the row's standing head,
            # and a fact that cannot name its head
            # cannot be told from another head's run.
            "head_sha": head_sha,
            # The run's start, its suite, and its own
            # id (GR #2593): the record keys the run
            # by its suite and the verdict judges the
            # standing runs by their starts — a fact
            # carrying neither cannot be told from
            # another suite's run of the same name,
            # which is the overwrite this cures.
            "started_at": str(run.get("started_at") or ""),
            "suite": suite.get("id") if isinstance(
                suite, dict) else None,
            "run_id": run.get("id"),
        }
        # The targets are derived from the delivery's
        # own facts, in two forms (GR #1852): the
        # delivery's named targets, and the standing
        # rows in this repository whose head is the
        # run's own head_sha. The named form is
        # GitHub's association, computed against the
        # PRs standing open — it ends at a PR's close,
        # so a carriage keyed on it alone freezes at
        # the merge instant (PR #1824's row: eight runs
        # standing queued forever, their completions
        # arriving named to no one). The head form
        # survives the merge: the run's head_sha is the
        # fact every delivery carries, and the row
        # carries its head — so a run settling after
        # its PR merged lands its fact on the row it
        # belongs to, in the delivery's own transaction,
        # with no outbound read and no poll. A delivery
        # deriving no target writes nothing, as before.
        targets: dict[int, int] = {}
        for target in run.get("pull_requests") or []:
            number = target.get("number")
            if number is not None:
                targets[int(number)] = ensure_pull_request(
                    self.db, repo_id, int(number))
        if head_sha:
            for pr_id, number in self.db.execute(
                    "SELECT id, number FROM pull_requests"
                    " WHERE repository_id = %s AND head = %s",
                    (repo_id, head_sha)).fetchall():
                targets.setdefault(int(number), int(pr_id))
        writes = []
        for number in sorted(targets):
            pr_id = targets[number]
            standing = self.db.execute(
                "SELECT checks FROM pull_requests WHERE id = %s",
                (pr_id,)).fetchone()
            checks = fold_run(
                (standing[0] if standing else None) or {},
                name, fact)
            self.db.execute(
                "UPDATE pull_requests SET checks = %s::jsonb"
                " WHERE id = %s",
                (json.dumps(checks), pr_id),
            )
            self._note("pull_requests", pr_id, f"{repo}#{number}")
            writes.append("pull_request.checks")
        return writes

    def _record_push(self, payload, repo, repo_id) -> list[str]:
        """A push's own row (GR #2138): the event itself,
        beside the effects it lands — one row per push,
        carrying the delivery's stated facts (the ref,
        the heads it moved between, the pusher, the
        commit count, the forced flag), keyed on its
        natural key (repository, ref, after-head) so a
        redelivered push updates in place or no-ops. The
        row stands in the delivery's transaction, ahead
        of the documents leg, and shares its fate: a
        refused delivery rolls the whole act back, row
        with it, and the refusal's receipt stands as the
        trigger fire."""
        ref = str(payload.get("ref") or "")
        after = str(payload.get("after") or "")
        if not ref or not after:
            return []  # a delivery stating neither a ref
            # nor a head states no push this layer can key
        pusher = str((payload.get("sender") or {}).get("login")
                     or (payload.get("pusher") or {}).get("name")
                     or "")
        commits = payload.get("commits") or []
        row = self.db.execute(
            "INSERT INTO pushes"
            " (repository_id, ref, before_sha, after_sha,"
            " pusher, commit_count, forced)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s)"
            " ON CONFLICT (repository_id, ref, after_sha)"
            " DO UPDATE SET before_sha = EXCLUDED.before_sha,"
            " pusher = EXCLUDED.pusher,"
            " commit_count = EXCLUDED.commit_count,"
            " forced = EXCLUDED.forced"
            " RETURNING id",
            (repo_id, ref, str(payload.get("before") or ""),
             after, pusher, len(commits),
             bool(payload.get("forced"))),
        ).fetchone()
        self._note("pushes", int(row[0]), f"{repo}:{ref}")
        return ["push.recorded"]

    def _gh_push(self, config, payload, observed_at) -> list[str]:
        """A push delivery's design documents (GR #1883):
        the standing trigger for the documents' currency.
        The delivery names the documents it moved (the
        paths and the head — a push payload carries no
        file body, for any file); their new forms ride
        the payload under ``documents``, read by the
        serve through the house's standing GitHub access
        in the delivery's own handling, and land here
        through the documents writer in this delivery's
        transaction. A moved document handed no form is a
        refusal in plain words — a sha never lands
        without the body it names — and the transaction
        rolls the whole delivery back with it. A removed
        document's row leaves the table, the read's
        absent form. A push moving no design document,
        or to a ref other than the default branch, writes
        no document — and every push writes its own row
        first (GR #2138)."""
        repo, repo_id = self._gh_repo_id(payload)
        writes: list[str] = self._record_push(payload, repo, repo_id)
        landed, removed = design_paths_changed(payload)
        if not landed and not removed:
            return writes
        handed = payload.get("documents") or {}
        for path in landed:
            form = handed.get(path)
            if isinstance(form, dict) and form.get("removed"):
                # The serve's read answered the platform's
                # positive absence for a path the delivery
                # named as moved — the document does not
                # stand at the pushed head, so its row's
                # removal is the write this path carries.
                removed = [*removed, path]
                continue
            if not isinstance(form, dict) or "body" not in form:
                raise ValueError(
                    f"the push to {repo} moved {path} but handed "
                    "no form for it — the document's new text is "
                    "the write's whole content, and a sha never "
                    "lands without the body it names")
            doc_id = upsert_repo_document(
                self.db, repo_id, path, str(form["body"]),
                sha=str(form.get("sha") or ""))
            self._note("repo_documents", doc_id, f"{repo}:{path}")
            writes.append("document.upsert")
        for path in removed:
            removed_id = remove_repo_document(self.db, repo_id, path)
            if removed_id is not None:
                self._note("repo_documents", removed_id,
                           f"{repo}:{path}")
                writes.append("document.removed")
        return writes
