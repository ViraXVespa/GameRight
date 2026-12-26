"""Shared helpers for the signaling fit suite, part 5 (issue #1942)."""
from signalingfitkit_a import *  # noqa: F401,F403


class SignalingFitKitE:
    def _fold_projection(self, page, events) -> dict:
        return page.evaluate("""(events) => {
          const f = fold(events);
          const items = {};
          for (const [k, i] of f.items) items[k] = {
            repo: i.repo, number: i.number, kind: i.kind,
            title: i.title, prState: i.prState, desk: i.desk,
            worker: i.worker, line: i.line,
            lineSource: i.lineSource,
            latest: i.latest ? i.latest.type : null,
            latestAt: i.latest
              ? tsMs(i.latest.occurred_at) : null,
            workLatest: i.workLatest ? i.workLatest.type : null };
          const workers = {};
          for (const [k, w] of f.workers) {
            const face = workerFace(w);
            workers[k] = {
              open: w.open, jobHolder: w.jobHolder,
              readonly: w.readonly,
              stale: w.stale, staleSince: w.staleSince,
              statedPhase: w.statedPhase,
              statedDoor: w.statedDoor, shade: w.shade,
              openItem: w.openItem ? w.openItem.key : null,
              last: w.last,
              lifecycles: Object.fromEntries(
                [...w.lifecycles].map(([lk, lc]) => [lk, {
                  last: lc.last, at: lc.at,
                  startedAt: lc.startedAt,
                  segmentAt: lc.segmentAt, phase: lc.phase,
                  door: lc.door, readonly: lc.readonly }])),
              items: w.items.map(i => i.key),
              face: { label: face.label, line: face.line,
                activity: face.activity, screen: face.screen,
                screenStatus: face.screenStatus,
                lastMove: face.lastMove },
              ref: workerRef(w), sortStart: workerSortStart(w),
              phase: workerPhase(w, f.items) };
          }
          const desks = {};
          for (const [k, d] of f.desks) desks[k] = {
            workers: d.workers.map(w => w.key), last: d.last };
          const jobs = {};
          for (const [k, j] of f.gpu.jobs) jobs[k] = {
            id: j.id, title: j.title, cls: j.cls,
            issue: j.issue, status: j.status,
            queuedAt: j.queuedAt, startedAt: j.startedAt,
            endedAt: j.endedAt, stagedNext: j.stagedNext,
            feederEntry: j.feederEntry };
          return { items, workers, desks, jobs,
            tenant: f.gpu.tenant ? f.gpu.tenant.id : null,
            staged: f.gpu.staged.map(j => j.id),
            rest: f.gpu.rest, held: f.gpu.held };
        }""", events)

    def _assert_the_live_desk_open_set(self, page):
        # The holder stands in the graph aged out of the
        # count: its layer stands up first (GR #1464 —
        # holders are off by default, and this read is of
        # the standing graph, not of the defaults).
        self._stand_full_set(page)
        facts = page.evaluate("""() => {
          const node = id => document.querySelector(
            '[data-node="' + id + '"]');
          const read = g => g ? {
            cls: g.getAttribute('class'),
            stale: g.getAttribute('data-stale'),
            aria: g.getAttribute('aria-label')
          } : null;
          const monitors = {};
          for (const s of document.querySelectorAll(
              '#monitorsrow .mstat')) {
            monitors[s.querySelector('.mname').textContent] =
              s.querySelector('.mcount').textContent;
          }
          return { monitors,
            stale: read(node('worker:GameRight|w-stale')),
            live: read(node('worker:GameRight|w-live')),
            holder: read(node('worker:DepthDriver|gpu-feeder')) };
        }""")
        self.assertEqual(facts["monitors"]["Workers"], "1")
        # The desks figure is the population (GR #1436):
        # the house's nine stand in the count, not the
        # feed's two desks with work in hand.
        self.assertEqual(facts["monitors"]["Desks"], "9")
        self.assertIsNotNone(facts["holder"])
        self.assertIsNotNone(facts["stale"])
        self.assertIn(" stale", " " + facts["stale"]["cls"])
        self.assertEqual(facts["stale"]["stale"], "1")
        self.assertTrue(
            facts["stale"]["aria"].endswith("— stale"),
            facts["stale"]["aria"])
        self.assertIsNotNone(facts["live"])
        self.assertNotIn(" stale", " " + facts["live"]["cls"])
        self.assertIsNone(facts["live"]["stale"])

    def _assert_the_readonly_pair(self, page):
        def scene():
            return page.evaluate("""() => {
              const node = id => document.querySelector(
                '[data-node="' + id + '"]');
              const read = g => {
                if (!g) return null;
                const shape = g.querySelector('.shape');
                return {
                  cls: g.getAttribute('class'),
                  ro: g.getAttribute('data-readonly'),
                  aria: g.getAttribute('aria-label'),
                  fill: shape ? shape.getAttribute('fill')
                              : null,
                  stroke: shape ? shape.getAttribute('stroke')
                                : null };
              };
              return {
                audit: read(node('worker:GameRight|w-audit')),
                build: read(node('worker:GameRight|w-build')) };
            }""")

        facts = scene()
        self.assertIsNotNone(facts["audit"])
        self.assertIsNotNone(facts["build"])
        self.assertEqual(facts["audit"]["ro"], "1")
        self.assertIn(" readonly", " " + facts["audit"]["cls"])
        self.assertEqual(facts["audit"]["fill"], "none",
                         "the read-only worker fills in")
        self.assertTrue(facts["audit"]["stroke"],
                        "the hollow form carries no outline")
        self.assertTrue(
            facts["audit"]["aria"].endswith("— read-only"),
            facts["audit"]["aria"])
        self.assertIsNone(facts["build"]["ro"])
        self.assertNotEqual(facts["build"]["fill"], "none",
                            "the write worker draws hollow")
        named = page.evaluate("""() => {
          document.getElementById('legendbtn').click();
          const legend = document.getElementById(
            'legendpop').textContent;
          const g = document.querySelector(
            '[data-node="worker:GameRight|w-audit"]');
          g.dispatchEvent(new MouseEvent('click',
            { bubbles: true }));
          const p = document.getElementById('nodepanel');
          return { legend,
            panel: p.hidden ? '' : p.textContent,
            fig: p.querySelector('.fig').className };
        }""")
        self.assertIn("Read-only worker", named["legend"],
                      "the legend names the form")
        self.assertIn("read-only worker", named["panel"],
                      "the card names the standing")
        self.assertIn("hollow", named["fig"],
                      "the card's figure is the hollow form")
        # The standing depth levels: wherever the worker
        # forms themselves stand, the distinction stands
        # with them — the form rides the shape, which no
        # depth thins.
        for depth in ("2", "1"):
            page.evaluate(
                """d => {
                  const b = document.querySelector(
                    '#settingspanel [data-depth="' + d + '"]');
                  if (b) b.click();
                }""", depth)
            page.wait_for_timeout(400)
            facts = scene()
            if facts["audit"] is not None:
                self.assertEqual(facts["audit"]["ro"], "1")
                self.assertEqual(facts["audit"]["fill"], "none",
                                 f"depth {depth} fills the "
                                 "read-only form in")
            if facts["build"] is not None:
                self.assertIsNone(facts["build"]["ro"])
                self.assertNotEqual(facts["build"]["fill"],
                                    "none")
