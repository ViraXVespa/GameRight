"""Issue #2840: a claim written inside a change is orphaned
when a banking landing ahead of it re-chains the baseline.
The claim and the re-bank are sibling statements of one
entry — each carries the shared history plus its own raise —
and the fold states the claimed form instead of the chain's,
so the scoped judgement's append-only leg reads the bank's
raise, standing in the tree's chain the whole time, as
removed by the change; the claim is refused and the change
is charged with the bank's growth and its own together. The
component tier rots a second way: the claim states an
absolute total written before the bank, so even honored it
judges the merged tree's measurement against a total the
bank's growth already passed.

These specimens stand in the records form the live tree
carries: a long-lived branch holding an in-change claim,
a re-banking landing chained on main by the landing act,
the branch merged up across it, judged in the change form.
"""
from filecaprecordskit import *  # noqa: F401,F403
from filecaprecordskit import RecordsRepoTestsBase  # noqa: E402,F401


def _banked_base(case):
    """Main at its first standing: a.py 600 and b.py 400
    banked as records, the component core banked at 1000."""
    write(case.root, "design/routes.yaml", COMPONENT_ROUTES)
    sized(case.root, "src/a.py", 600)
    sized(case.root, "src/b.py", 400)
    bank(case.root,
         {"path": "src/a.py", "bytes": 600,
          "raises": [raise_rec(None, 600, "the standing form", "#1")]},
         {"path": "src/a.py"})
    bank(case.root,
         {"path": "src/b.py", "bytes": 400,
          "raises": [raise_rec(None, 400, "the standing form", "#1")]},
         {"path": "src/b.py"})
    bank(case.root,
         {"component": "core", "bytes": 1000,
          "raises": [raise_rec(None, 1000, "the standing form", "#1")]},
         {"component": "core"})
    render(case.root)
    case._commit_all("base: the chain banked at 1000")


def _the_change(case):
    """The long-lived branch: a.py grows to 800, carried by
    its own per-file claim and by the component claim —
    core at 1200, the raise written against the chain as
    it stood at the branch's writing (1000)."""
    case._git("checkout", "-b", "the-change")
    sized(case.root, "src/a.py", 800)
    claim(case.root, "raise",
          {"path": "src/a.py", "bytes": 800,
           "raises": [raise_rec(None, 600, "the standing form", "#1"),
                      raise_rec(600, 800, "the change's growth", "#2840")]},
          {"path": "src/a.py"})
    claim(case.root, "raise",
          {"component": "core", "bytes": 1200,
           "raises": [raise_rec(None, 1000, "the standing form", "#1"),
                      raise_rec(1000, 1200, "the change's growth", "#2840")]},
          {"component": "core"})
    render(case.root)
    case._commit_all("the change: a.py at 800, core claimed at 1200")


def _the_rebank(case):
    """Main re-banks ahead of the change: b.py grows to
    500, and the banking landing's claims — b.py's and
    the component's (core at 1100) — stand on main in
    claim form, as a banking landing's claims stand
    until a landing act chains them. The re-banking
    landing the change then merges up."""
    case._git("checkout", "main")
    sized(case.root, "src/b.py", 500)
    claim(case.root, "raise",
          {"path": "src/b.py", "bytes": 500,
           "raises": [raise_rec(None, 400, "the standing form", "#1"),
                      raise_rec(400, 500, "the re-bank's growth", "#2")]},
          {"path": "src/b.py"})
    claim(case.root, "raise",
          {"component": "core", "bytes": 1100,
           "raises": [raise_rec(None, 1000, "the standing form", "#1"),
                      raise_rec(1000, 1100, "the re-bank's growth", "#2")]},
          {"component": "core"})
    render(case.root)
    case._commit_all("the re-bank: b.py at 500, core banked at 1100")


def _merged_up(case):
    case._git("checkout", "the-change")
    case._merge_up()
    return case._judge()


class MergedClaimTests(RecordsRepoTestsBase):
    def test_the_merged_up_component_claim_stands(self):
        _banked_base(self)
        _the_change(self)
        _the_rebank(self)
        result = _merged_up(self)
        self.assertEqual(result.status, "PASS", result.lines)
        self.assertEqual(result.fields.get("change_claim_problems", 0), 0)

    def test_a_record_the_change_removes_still_refuses(self):
        # The append-only guard's own ground: the bank's
        # record for the component — the claim carrying
        # the 1000 -> 1100 raise — deleted from the tree
        # by the change, so the raise stands in no record
        # the tree carries: the refusal stands, in the
        # leg's own words.
        _banked_base(self)
        _the_change(self)
        _the_rebank(self)
        self._git("checkout", "the-change")
        self._merge_up()
        folder = self.root / baselinerecords.records_dir_rel(CAP, self.root)
        banked = [
            path for path in folder.glob("*.json")
            if '"component": "core"' in path.read_text(encoding="utf-8")
            and '"to": 1100' in path.read_text(encoding="utf-8")
        ]
        self.assertEqual(len(banked), 1)
        banked[0].unlink()
        result = self._judge()
        self.assertEqual(result.status, "FAIL", result.lines)
        self.assertTrue(
            any("append-only" in line for line in result.lines),
            result.lines,
        )

    def test_the_merged_up_dupe_claim_stands(self):
        # The dupe sibling of the same orphaning: the
        # change claims two further paths for a standing
        # dupe (its claim the greatest standing, as the
        # component claim is); main banks one more; merged
        # up, the claim is judged against the composed
        # standing form.
        write(self.root, "src/x.py", "0123456789")
        write(self.root, "src/y.py", "0123456789")
        bank(self.root,
             {"dupe": "dup.py", "paths": ["src/x.py", "src/y.py"],
              "raises": [raise_rec(None, ["src/x.py", "src/y.py"],
                                   "the standing form", "#1")]},
             {"dupe": "dup.py"})
        render(self.root)
        self._commit_all("base: the dupe banked at two paths")
        self._git("checkout", "-b", "the-change")
        write(self.root, "src/w.py", "0123456789")
        write(self.root, "src/v.py", "0123456789")
        claim(self.root, "raise",
              {"dupe": "dup.py",
               "paths": ["src/x.py", "src/y.py", "src/w.py", "src/v.py"],
               "raises": [
                   raise_rec(None, ["src/x.py", "src/y.py"],
                             "the standing form", "#1"),
                   raise_rec(["src/x.py", "src/y.py"],
                             ["src/x.py", "src/y.py", "src/w.py",
                              "src/v.py"],
                             "the change's further copies", "#2840"),
               ]},
              {"dupe": "dup.py"})
        render(self.root)
        self._commit_all("the change: the dupe claimed at four paths")
        self._git("checkout", "main")
        write(self.root, "src/z.py", "0123456789")
        claim(self.root, "raise",
              {"dupe": "dup.py",
               "paths": ["src/x.py", "src/y.py", "src/z.py"],
               "raises": [
                   raise_rec(None, ["src/x.py", "src/y.py"],
                             "the standing form", "#1"),
                   raise_rec(["src/x.py", "src/y.py"],
                             ["src/x.py", "src/y.py", "src/z.py"],
                             "the re-bank's fourth copy", "#2"),
               ]},
              {"dupe": "dup.py"})
        render(self.root)
        self._commit_all("the re-bank: the dupe banked at three paths")
        self._git("checkout", "the-change")
        self._merge_up()
        result = self._judge()
        self.assertEqual(result.status, "PASS", result.lines)
        self.assertEqual(result.fields.get("change_claim_problems", 0), 0)
