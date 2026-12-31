from __future__ import annotations
import threading
import time


#: The standing sampler's interval (GR #2010): one
#: sample per thirty seconds — fine against the series'
#: six-hundred-second window (twenty points stand in it
#: at the cadence) and cheap against the store (one
#: bounded read and one row per interval).
SAMPLE_INTERVAL_SECONDS = 30.0


class DomainServeSampler:
    def start_sampler(self, stop: threading.Event,
                      viewers=None) -> None:
        """The standing sampler (GR #2010): one sample
        per interval, written from the standing document
        through :meth:`DomainServeHealth.note_sample`'s
        own derivation — a wall-clock writer for the
        series' wall-clock window. It stands because the
        read-triggered writer starved the window: a
        sample landed only on a full state read, the
        page's polls are answered conditionally
        (GR #2420) while the generation stands, and the
        window emptied to the last reader's own point.
        The sampler reads the standing document on the
        interval whatever any reader does, so the window
        carries the standing figures at the cadence
        whatever the traffic.

        The loop survives its cycles in the refresher's
        form: a cycle's failure closes the cycle, never
        the thread, and a failed sample never fails the
        serve — note_sample already swallows its own.
        The sample rows accumulate at this bounded
        cadence; their retention stands under
        GR #1760's open history question, which this
        build does not decide."""
        from .. import domainread

        def run() -> None:
            while not stop.is_set():
                try:
                    db = self._connect()
                    try:
                        document = domainread.read_page_state(db)
                    finally:
                        db.close()
                    count = viewers() if viewers is not None else 0
                    self.note_sample(
                        time.time(), count, document)
                except Exception:
                    pass
                stop.wait(SAMPLE_INTERVAL_SECONDS)

        self._sampler_thread = threading.Thread(
            target=run, daemon=True, name="signal-samples-sampler")
        self._sampler_thread.start()
