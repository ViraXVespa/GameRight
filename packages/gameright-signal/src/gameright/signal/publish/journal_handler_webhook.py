from __future__ import annotations
import hashlib
import hmac
import json
import time
from ..envelope import Event, make_event
from ..convert import convert, table_webhook_payload
from .receipts import alias_finish_event, webhook_receipt


class JournalHandlerWebhook:
    def _post_github_webhook(self) -> None:
        raw = self._body()
        signature = self.headers.get("X-Hub-Signature-256", "")
        expected = "sha256=" + hmac.new(
            self.__class__._serve.webhook_secret.encode("utf-8"), raw, hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(signature, expected):
            # The refusal itself is journaled (GR #1173),
            # latched per reason: an unverified delivery
            # carries no trusted repo, so the receipt
            # names none. The receipt is best-effort at
            # the refusal point — the refusal's response
            # stands whether or not it lands.
            now = time.time()
            suppressed = self.__class__._serve.refusals.earn("signature", now)
            if suppressed is not None:
                detail = ("a delivery's signature did not "
                          "verify; the delivery was refused "
                          "and nothing it carried was read")
                if suppressed:
                    detail += (f"; {suppressed} more refused "
                               "inside the latch's hour")
                try:
                    self.__class__._serve.append_and_signal(webhook_receipt(
                        outcome="refused", detail=detail,
                        summary=("GitHub webhook: a delivery "
                                 "was refused — its signature "
                                 "did not verify."),
                        source_key=("trigger:webhook:refused:"
                                    f"signature:{int(now // 3600)}"),
                        now=now))
                except Exception:
                    pass
            self._send(401, {"error": "webhook signature does not verify"})
            return
        try:
            payload = json.loads(raw or b"{}")
        except ValueError as exc:
            now = time.time()
            suppressed = self.__class__._serve.refusals.earn("unparseable", now)
            if suppressed is not None:
                detail = ("a delivery's payload did not "
                          "parse; the delivery was refused")
                if suppressed:
                    detail += (f"; {suppressed} more refused "
                               "inside the latch's hour")
                try:
                    self.__class__._serve.append_and_signal(webhook_receipt(
                        outcome="refused", detail=detail,
                        summary=("GitHub webhook: a delivery "
                                 "was refused — its payload "
                                 "did not parse."),
                        source_key=("trigger:webhook:refused:"
                                    f"unparseable:{int(now // 3600)}"),
                        now=now))
                except Exception:
                    pass
            self._send(400, {"error": f"unparseable payload: {exc}"})
            return
        event_name = self.headers.get("X-GitHub-Event", "")
        # Conversion is the boundary registry's act
        # (GR #1565): the serve invokes the one
        # registered converter for the delivery kind,
        # and the delivery's board facts stand tabled
        # in the typed store in the same act — no
        # derivation stage stands between the door and
        # the journal. The settled-green wake's holder
        # read (GR #1538) rides the same conversion
        # through the same seam.
        events = convert("github.webhook", self.__class__._serve.config, event_name, payload,
                         observed_at=time.time(),
                         checks_reader=self.__class__._serve.checks_reader,
                         holder_reader=self.__class__._serve.holder_reader)
        if self.__class__._serve.store is not None:
            try:
                table_webhook_payload(self.__class__._serve.store, event_name, payload)
            except Exception as exc:
                # Tabling is the store's currency, not
                # the delivery's acceptance: the events
                # stand appended below on their own
                # merits — and the failure is recorded
                # in the store's evaluation health
                # (component boundary-tabling), never
                # swallowed. If the store cannot take
                # even the record, the appends below
                # are the record of last resort.
                try:
                    self.__class__._serve.store.record_evaluation(
                        "boundary-tabling", at=time.time(),
                        outcome="failed",
                        detail=f"{event_name}: {exc}")
                except Exception:
                    pass
        results = [self.__class__._serve.append_and_signal(event) for event in events]
        # A verified delivery that carries no movement
        # the journal records leaves no receipt (GR
        # #1728, the receipts rule): the delivery fired
        # and completed its action — there was nothing
        # to record — and a successful firing is not
        # tracked. GR #1173's quiet receipt, and GR
        # #1514's latch that bounded it (24,556 quiet
        # receipts in the 2026-12-20 window count, 92.8%
        # of them check_run residue), retire with the
        # rule: the intake journals its failures — the
        # refusals above — and its successes stand in
        # db history, not in standing receipts.
        self._send(200, {"appended": sum(1 for r in results if r.inserted),
                          "duplicates": sum(1 for r in results if not r.inserted),
                          "seqs": [r.seq for r in results]})
        return
