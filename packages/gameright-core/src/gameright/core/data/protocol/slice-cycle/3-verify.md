## 3. Verify

- Use the cheapest check that would fail if the outcome were wrong (`gameright prove`, driven by the tree's `design/prove_rules.yaml`).
- A failed or stale baseline is not evidence: fix the cause and capture again. Review wide view first, then details; compare against accepted intent and a reference {{owner}} confirmed, not merely a previous run of the same code. Visual review defaults to isolated review; OCR is for text, not shapes. Gates passing does not establish visual or audio acceptance.
- Read each run's result and summary once via `gameright look summary JOB`. Do not call unread errors harmless. A same-command retry is for truncation, timeout, crash, busy lock, or wrong scene, once. Prove is one small corrective edit and one rerun; still red, stop and report the log path. Retries stay in the session that ran the check.
