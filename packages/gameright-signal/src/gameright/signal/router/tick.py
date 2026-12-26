from __future__ import annotations
from ..envelope import Event, format_ts, make_event
from .vocabulary import FLAG_AGEING, GPU_UNSUBMITTED_STALL, GREEN_PR_STALL, ORCHESTRATOR, PRINCIPAL, Signal, WATERMARK_STALE


class RouterTick:
    def tick(self, now: float) -> list[Signal]:
        before = len(self.sink.signals)
        # Claim stalls: measured against the claim's own declared
        # expectation, live-resolved before firing (§5 #13).
        for (repo, number), claim in list(self._claims.items()):
            deadline = claim.get("deadline")
            if deadline is None or now <= deadline:
                continue
            last_movement = self._issue_movement.get((repo, number), 0.0)
            if last_movement > deadline:
                continue  # it moved; the stall cannot survive its own check
            stage = self._stall_stage.get((repo, number), 0)
            window = max(deadline - claim["claimed_at"], 1.0)
            if stage == 0:
                self._stall_stage[(repo, number)] = 1
                self._emit("stall", "desk",
                           f"{repo}#{number} gone quiet past its declared expectation "
                           f"(\"{claim['expected']}\" by {format_ts(deadline)}); last movement "
                           f"{format_ts(last_movement)} — stall packet, not a riddle ({format_ts(now)})",
                           {"issue": number, "repo": repo}, "timer.stall", deadline, now)
            elif stage == 1 and now > deadline + window:
                self._stall_stage[(repo, number)] = 2
                self._emit("stall", ORCHESTRATOR,
                           f"{repo}#{number} still quiet at second expiry (declared expectation "
                           f"was {format_ts(deadline)}) ({format_ts(now)})",
                           {"issue": number, "repo": repo}, "timer.stall", deadline, now)
        # Green PRs unmerged past 15 minutes.
        for (repo, number), since in list(self._green_since.items()):
            pr = self._live_pr(repo, number)
            if pr is None or pr.state != "open":
                self._green_since.pop((repo, number), None)
                continue
            if now - since > GREEN_PR_STALL:
                self._green_since.pop((repo, number), None)
                self._emit("stall", "landing owner",
                           f"PR {repo}#{number} green + mergeable and unmerged for "
                           f"{int((now - since) // 60)} min ({format_ts(now)})",
                           {"pr": number, "repo": repo}, "timer.stall", since + GREEN_PR_STALL, now)
        # A staged GPU successor unsubmitted a minute after a finish.
        if self._gpu_finish_at is not None and now - self._gpu_finish_at > GPU_UNSUBMITTED_STALL:
            staged = [j for j in self.staging_provider() if j.kind == "productive"]
            running = False
            if self.queue is not None:
                running = any(j.state == "running" for j in self.queue.jobs())
            if staged and not running:
                finish_at = self._gpu_finish_at
                self._gpu_finish_at = None
                self._emit("stall", ORCHESTRATOR,
                           f"Staged GPU job {staged[0].id} ({staged[0].issue_ref}) unsubmitted "
                           f"{int(now - finish_at)}s after the channel freed ({format_ts(now)})",
                           {"job": staged[0].id}, "timer.stall", finish_at + GPU_UNSUBMITTED_STALL, now)
            else:
                self._gpu_finish_at = None
        # Flag ageing at 4h / 12h / 20h (§5 #16).
        if self.github is not None:
            pass  # flags are tracked from their events, below
        for flag_id, signaled in list(self._flag_age_signaled.items()):
            raised = next(
                (ev.occurred_at for _seq, ev in self._journal_events
                 if ev.type == "flag.raised" and str(ev.refs.get("flag")) == flag_id),
                None,
            )
            if raised is None:
                continue
            for threshold in FLAG_AGEING:
                if now - raised >= threshold and threshold not in signaled:
                    signaled.add(threshold)
                    receiver = PRINCIPAL if threshold >= FLAG_AGEING[-1] else ORCHESTRATOR
                    self._emit("flag", receiver,
                               f"The Author's flag {flag_id} is {int(threshold // 3600)}h old and "
                               f"unresolved (raised {format_ts(raised)}, read live {format_ts(now)})",
                               {"flag": flag_id}, "timer.flag_ageing", raised + threshold, now)
        # Question deadlines (§3.10).
        for outcome in self.questions.tick(now):
            question = outcome.question
            if outcome.kind == "default_applied":
                self.journal.append(make_event(
                    "question.default_applied", occurred_at=now, observed_at=now, provenance="derived",
                    source_key=f"questions:{question.repo}#{question.issue}:{question.packet.question}:applied:{now:.3f}",
                    source_record={"question": question.packet.question, "default": question.packet.default},
                    ingress="router", repo=question.repo,
                    refs={"issue": question.issue},
                    summary=f"Decision default applied on {question.repo}#{question.issue}: {question.packet.default}",
                ))
                self._emit("question.deadline", ORCHESTRATOR,
                           f"Decision packet on {question.repo}#{question.issue} reached its deadline; "
                           f"default applied and recorded: {question.packet.default} ({format_ts(now)})",
                           {"issue": question.issue, "repo": question.repo}, "timer.question", now, now,
                           packet={"action": "post_comment", "repo": question.repo,
                                   "issue": question.issue, "body": outcome.record_text})
            else:
                self._emit("question.deadline", PRINCIPAL,
                           f"Reserved decision packet on {question.repo}#{question.issue} is at its "
                           f"deadline — escalation only, nothing applied. Question: "
                           f"{question.packet.question} | Recommendation: {question.packet.recommendation} "
                           f"| Options: {question.packet.options} | Parked: {question.repo}#{question.issue} "
                           f"({format_ts(now)})",
                           {"issue": question.issue, "repo": question.repo}, "timer.question", now, now)
        # Adapter watermarks (§5 #17).
        for name, watermark in list(self._watermarks.items()):
            if now - watermark > WATERMARK_STALE and name not in self._stale_signaled:
                self._stale_signaled.add(name)
                self._emit("unhealthy", ORCHESTRATOR,
                           f"Adapter {name} watermark stale since {format_ts(watermark)} "
                           f"(>{WATERMARK_STALE}s, read {format_ts(now)}) — movement from that "
                           "source is not current",
                           {"adapter": name}, "timer.watermark", watermark + WATERMARK_STALE, now)
        return self.sink.signals[before:]
