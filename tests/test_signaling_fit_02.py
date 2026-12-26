from signalingfitkit import *  # noqa: F401,F403
from signalingfitkit import SignalingFitFixture
from signalingfitfeeds_a import *  # noqa: F401,F403
from signalingfitfeeds_b import *  # noqa: F401,F403
from signalingfitfeeds_c import *  # noqa: F401,F403
from signalingfitfeeds_d import *  # noqa: F401,F403
from signalingfitfeeds_e import *  # noqa: F401,F403
from signalingfitfeeds_f import *  # noqa: F401,F403
from signalingfitfeeds_g import *  # noqa: F401,F403
from signalingfitfeeds_h import *  # noqa: F401,F403
from signalingfitfeeds_i import *  # noqa: F401,F403


class SignalingFit02Tests(SignalingFitFixture):
    def test_worker_tags_are_the_number_or_a_gap(self):
        holder = {"feed": supply_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const out = {};
              for (const id of ["w-moved", "w-labelled",
                                "w-noref"]) {
                const g = document.querySelector(
                  '[data-node="worker:GameRight|' + id + '"]');
                const tag = g.querySelector('.tag');
                out[id] = tag ? tag.textContent : null;
              }
              return out;
            }""")
            # The tag's place carries the bare #NNNN or
            # nothing (#1179): a labelled worker's tag is
            # its number alone — the label stands in its
            # flyout, not beside the node — and a worker
            # whose record carries no reference stands with
            # an empty tag, the gap shown as a gap, never a
            # title fragment in the tag's place.
            self.assertEqual(facts["w-moved"], "#1178")
            self.assertEqual(facts["w-labelled"], "#1180")
            self.assertEqual(facts["w-noref"], "")
        finally:
            page.close()

    def test_a_numberless_job_item_reads_its_title_in_the_list(self):
        holder = {"feed": numberless_job_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const refs = [...document.querySelectorAll(
                '.tile .tref')].map(s => s.textContent);
              return { refs,
                text: document.body.innerText };
            }""")
            # The work-in-hand list labels an item by the
            # reference its record carries (#1425): a
            # numbered item by its repo and number, as ever;
            # a numberless job by its own title; a job with
            # no title by its kind named plainly. The null
            # reference stands nowhere on the page.
            self.assertIn("GameRight #1425", facts["refs"])
            self.assertIn("sshd log probe for GR #1315",
                          facts["refs"])
            self.assertIn("Job", facts["refs"])
            self.assertNotIn("#null", facts["text"])
        finally:
            page.close()

    def test_a_feeder_pair_stands_once(self):
        holder = {"feed": feeder_pair_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const title = "DD #2340 corpus v2 re-standing";
              const titled = [...document.querySelectorAll(
                '#tree [data-node]')].filter(n =>
                  n.textContent.includes(title));
              return {
                titled: titled.map(n =>
                  n.getAttribute('data-node')),
                tenants: document.querySelectorAll(
                  '[data-node^="gpu:gpu-tenant"]').length,
                staged: document.querySelectorAll(
                  '[data-node^="gpu:gpu-staged"]').length,
                jobWorker: !!document.querySelector(
                  '[data-node="worker:DepthDriver|gpu-feeder"]'),
                seatWorker: !!document.querySelector(
                  '[data-node="worker:DepthDriver|hq-seat"]')
              };
            }""")
            # One feeder entry is one work (#1179): the
            # feeder's read and the poller's catch-up fold
            # into a single job — the lane's tenant, with no
            # staged twin of itself behind it — under the
            # one worker the merged record names; the work's
            # full title stands only on the tenant's node,
            # once on the whole graph.
            self.assertEqual(facts["tenants"], 1)
            self.assertEqual(facts["staged"], 0)
            self.assertEqual(len(facts["titled"]), 1)
            self.assertTrue(facts["jobWorker"])
            self.assertFalse(facts["seatWorker"])
        finally:
            page.close()

    def test_lane_points_carry_issue_labels_like_the_rest(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const tag = sel => {
                const g = document.querySelector(sel);
                const t = g && g.querySelector('.tag');
                return t ? t.textContent : null;
              };
              return {
                tenant: tag('[data-node="gpu:gpu-tenant:job-tenant"]'),
                staged: [1, 2, 3].map(i =>
                  tag('[data-node="gpu:gpu-staged:job-staged-' +
                    i + '"]'))
              };
            }""")
            # The lane's points carry the compact issue label
            # the workers wear (#1241): the number the job's
            # own record states, beside the point — the
            # tenant's #2340 and each staged job's number,
            # read the same way as the workers' tags.
            self.assertEqual(facts["tenant"], "#2340")
            self.assertEqual(facts["staged"],
                             ["#2350", "#2351", "#2352"])
        finally:
            page.close()

    def test_a_lane_point_with_no_issue_on_its_record_states_the_case(self):
        holder = {"feed": lane_gap_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const tag = sel => {
                const g = document.querySelector(sel);
                const t = g && g.querySelector('.tag');
                return t ? t.textContent : null;
              };
              const g = document.querySelector(
                '[data-node="gpu:gpu-tenant:job-unlinked"]');
              g.dispatchEvent(new MouseEvent('click',
                {bubbles: true}));
              return {
                tenant: tag(
                  '[data-node="gpu:gpu-tenant:job-unlinked"]'),
                staged: tag('[data-node="gpu:gpu-staged:job-linked"]'),
                card: document.getElementById('nodepanel').textContent
              };
            }""")
            # No number is invented for a job whose record
            # states none (#1241): its tag stands empty, and
            # the flyout states the case in words — while the
            # staged job behind it carries its number and is
            # named by it in the same card.
            self.assertEqual(facts["tenant"], "")
            self.assertEqual(facts["staged"], "#2355")
            self.assertIn("its record names no issue for this work",
                          facts["card"])
            self.assertIn("DepthDriver#2355", facts["card"])
        finally:
            page.close()
