from __future__ import annotations
from ..affectedrun import (
    AFFECTED_FILE,
    Found,
    Path,
    Selection,
    _clip_line,
    _plan_figures,
    _resolve_out,
    all_test_files,
    changed_files,
    discover_default_branch,
    e2e_needed,
    guard_needed,
    load_declaration,
    needed_guards,
    parse_failure_blocks,
    platformfact,
    render_ci_workflow,
    run_selection,
    select_affected,
    standing_verdict,
    test_module,
)


class _AffectedRunStage3:
    def _stage3(self) -> bool:
        if self.run:
            if not self.modules:
                # An empty selection is not a measurement (issue
                # #1011): no test ran, so no test outcome stands
                # behind this verdict. Its state is stated —
                # INFO on the RESULT line, state=unmeasured in the
                # fields — distinct from the PASS a measured run
                # earns and from a FAIL, so a reader can tell
                # "nothing was selected" from "everything selected
                # passed".
                self.lines.append(
                    "affected: nothing ran — the selection is empty, so "
                    "this verdict is unmeasured: no test outcome stands "
                    "behind it."
                )
                self.fields["state"] = "unmeasured"
                self.result = Found(lines=self.lines, status="INFO", fields=self.fields)
                return True
            if self.files_arg is None and self.base is None and not self.all_tests:
                # The standing-verdict read (issue #2090, act
                # 4): on the default derivation — the one the
                # board shares — a head whose board verdict
                # already stands is not re-performed locally.
                # The read fails closed: any question it cannot
                # settle runs the selection exactly as before,
                # and its standing-down is named in the account.
                self.vkind, self.vreason, self.vpr = standing_verdict(self.root)
                self.stands = self.vkind == "full"
                if self.vkind == "pr":
                    # Road two covers the local selection only
                    # where it stands inside the PR selection
                    # the board judged.
                    self.pr_selection = (
                        self.selection
                        if self.pr
                        else select_affected(self.root, self.decl, self.files, pr=True)
                    )
                    self.stands = set(self.selection.selected) <= set(
                        self.pr_selection.selected
                    )
                    if not self.stands:
                        self.vreason = (
                            "the local selection reaches past PR "
                            f"#{self.vpr}'s judged selection"
                        )
                if self.stands:
                    self.lines.insert(
                        1,
                        "affected: stood down on the standing board "
                        f"verdict — {self.vreason}; no suite re-ran "
                        "(issue #2090).",
                    )
                    self.fields["state"] = "standing"
                    self.fields["standing_verdict"] = self.vreason
                    self.fields["run_groups"] = []
                    self.result = Found(
                        lines=self.lines, status="PASS", fields=self.fields
                    )
                    return True
                self.lines.append(
                    "affected: the standing-verdict read stood down — "
                    f"{self.vreason}; the selection runs."
                )
            self.results = run_selection(self.root, self.decl, sorted(self.selection.selected), self.timeout)
            self.worst = 0
            self.run_groups = []
            self.summary: list[str] = []
            self.failing = 0
            for self.suite, self.names, self.code, self.output in self.results:
                self.run_groups.append({"suite": self.suite, "modules": len(self.names), "exit": self.code})
                self.lines.append(
                    f"affected: ran {self.suite} ({len(self.names)} module(s)) — unittest exit {self.code}."
                )
                if self.code == 0:
                    continue
                self.worst = self.worst or self.code
                self.failing += 1
                self.entries = parse_failure_blocks(self.output)
                if self.entries:
                    # The bounded account that will lead the body:
                    # this suite's first failure, named with its
                    # exception line, and the count of the rest.
                    self.kind, self.test, self.exception = self.entries[0]
                    self.summary.append(f"  {self.suite}: {self.kind}: {_clip_line(self.test)}")
                    if self.exception:
                        self.summary.append(f"    {_clip_line(self.exception)}")
                    if len(self.entries) > 1:
                        self.summary.append(
                            f"  {self.suite}: … and {len(self.entries) - 1} more failing "
                            f"test(s) in this suite — the full account stands below."
                        )
                    # The run's output ends by naming what failed —
                    # each failing test and its assertion — not by
                    # burying it in the child's output (issue #854).
                    for self.kind, self.test, self.exception in self.entries:
                        self.lines.append(
                            f"  {self.kind}: {self.test} — {self.exception}" if self.exception else f"  {self.kind}: {self.test}"
                        )
                else:
                    self.tail = self.output.strip().splitlines()
                    self.last = self.tail[-1] if self.tail else ""
                    self.summary.append(
                        f"  {self.suite}: exit {self.code}, no failure block parsed"
                        + (f" — last output: {_clip_line(self.last)}" if self.last else ".")
                    )
                    self.lines.extend(f"  {line}" for line in self.tail[-5:])
            if self.summary:
                # The failure account leads the body, directly
                # under the header line and before the selection
                # listing (issue #1554): the stdout budget serves
                # the head, so what failed is printed before any
                # omission can apply — the budget may cut the
                # narration below, never this account.
                self.lines[1:1] = [
                    f"affected: {self.failing} failing suite(s) — the failure "
                    f"account (every failing test stands named at the "
                    f"run's end, below):",
                    *self.summary,
                ]
            self.fields["run_exit"] = self.worst
            self.fields["run_groups"] = self.run_groups
            self.fields["state"] = "measured"
            self.result = Found(
                lines=self.lines,
                status="PASS" if self.worst == 0 else "FAIL",
                fields=self.fields,
            )
            return True
        self.result = Found(lines=self.lines, status="PASS", fields=self.fields)
        return False
