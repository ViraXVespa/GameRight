from __future__ import annotations
from boardstatekit import *  # noqa: F401,F403
from gameright.signal.boardstate import (  # noqa: E402
    FLAG_BLOCKED_UNNAMED, FLAG_DEPENDENTS_UNWIRED, FLAG_FILING_NO_ACCEPTANCE,
    FLAG_FINDING_NO_DISPOSITION, FLAG_GROUPING_NO_DOOR,
    FLAG_GROUPING_NO_MILESTONE, FLAG_GROUPING_UNDECLARED_DOOR,
    FLAG_SPENT_LINK, FLAG_UNTRIAGED_FILING, FILING_FLAG_FORMS,
    GROUPING_FLAG_FORMS, JOURNAL_FLAG_FORMS, BlockerRef, BoardIssue,
    DoorReading, acceptance_head, apply_plan, declared_dependents,
    declared_disposition, flag_key, flag_record, named_bars, read_board,
    reconcile_board,
)
from boardstatekit import door_reading, issue


class Grouping_part2:
    def test_an_exception_record_names_its_area_and_is_not_judged(self):
        board = [
            issue(900, labels=("priority:high",), milestone="M6", parent=()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("none", "door:page"), door="page")),
            issue(902, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("none", "programme"),
                                         exception="programme")),
            # A declared doorless row stands as its class.
            issue(903, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("row", "shared-store"),
                                         exception="doorless")),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {})

    def test_an_undecided_row_is_the_map_checks_finding_not_this_axis(self):
        board = [
            issue(900, labels=("priority:high",), milestone="M6", parent=()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("none", "door:page"), door="page")),
            issue(902, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("row", "core-status"),
                                         undecided=True)),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {})

    def test_a_record_naming_an_undeclared_door_flags_without_a_family(self):
        board = [
            issue(950, labels=("priority:low",), milestone="M6", parent=(),
                  door_read=door_reading(record=("none", "door:router"),
                                         miss=("door", "router"))),
            issue(951, labels=("priority:low",), parent=(),
                  door_read=door_reading(record=("row", "core-status"),
                                         miss=("row", "core-status"))),
        ]
        flags, _plan = self.forms(board)
        # No family evidence is needed — the record itself
        # is the claim — and the miss outranks the bare
        # family on #951 (it also carries no milestone).
        self.assertEqual(flags, {950: FLAG_GROUPING_UNDECLARED_DOOR,
                                 951: FLAG_GROUPING_UNDECLARED_DOOR})

    def test_an_unread_map_judges_no_door_fact(self):
        # door_read None across the board: the family's
        # milestone half still judges; the door half is
        # silent, never on a guess.
        board = [
            issue(900, labels=("priority:high",), parent=()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,)),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {900: FLAG_GROUPING_NO_MILESTONE})

    def test_a_row_record_on_a_map_without_a_codemap_flags_no_door(self):
        # The game tree's shape: routes stand, no code-map —
        # a row record cannot resolve there, and where its
        # family resolves doors outright, it flags.
        board = [
            issue(900, repo="ViraXVespa/WhatDwellsBelow",
                  labels=("priority:high",), milestone="M6", parent=()),
            issue(901, repo="ViraXVespa/WhatDwellsBelow",
                  labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("none", "door:page"), door="page")),
            issue(902, repo="ViraXVespa/WhatDwellsBelow",
                  labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("row", "hub-state"))),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {902: FLAG_GROUPING_NO_DOOR})
