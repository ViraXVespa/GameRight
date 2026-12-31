from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from unittest import mock  # noqa: E402
from gameright.signal import domainread  # noqa: E402
from gameright.signal.domainread import reads as read_reads  # noqa: E402
from gameright.signal.domainread import refresh as read_refresh  # noqa: E402


def _renamed_corrections_build():
    """The next build, as a landing presents it: the
    standing acts with one view's statement carrying
    a renamed column — standing_corrections'
    corrected_at standing as corrected_moment, the
    GR #2240 specimen's shape (GR #2239's stale to
    alive on the workers views). The rename is
    carried through both of its consumers in the
    same build, as a landing carries it: the
    corrections window's statement, which selects
    and orders by the column, and the page
    binding's order over that window."""
    acts = []
    for act in read_refresh.READ_ACTS:
        acts.append(tuple(
            statement.replace(
                "c.ground, c.corrected_at",
                "c.ground, c.corrected_at AS corrected_moment",
            )
            if statement.startswith(
                "CREATE OR REPLACE VIEW standing_corrections")
            and not statement.startswith(
                "CREATE OR REPLACE VIEW standing_corrections_window")
            else statement.replace(
                "ground, corrected_at",
                "ground, corrected_moment",
            ).replace(
                "ORDER BY corrected_at DESC",
                "ORDER BY corrected_moment DESC",
            )
            if statement.startswith(
                "CREATE OR REPLACE VIEW standing_corrections_window")
            else statement
            for statement in act
        ))
    statements = tuple(
        statement for act in acts for statement in act)
    changed = [
        new for act, old_act in zip(acts, read_refresh.READ_ACTS)
        for new, old in zip(act, old_act) if new != old
    ]
    assert len(changed) == 2
    assert all("corrected_moment" in new for new in changed)
    bindings = tuple(
        (member, view, "corrected_moment DESC")
        if member == "corrections" else (member, view, order)
        for member, view, order in read_reads._PAGE_BINDINGS
    )
    return acts, statements, bindings


class DomainReadPostgres_part10:
    """The read-layer apply's rename leg (GR #2258):
    a view column rename applies clean through the
    apply, no hand act — the drop-and-recreate the
    GR #2240 discharge performed by hand, standing
    as the apply's own act."""

    def test_a_view_column_rename_applies_clean(self):
        # setUp's apply stood the layer in this
        # build's form. The next build renames a
        # standing view's column: CREATE OR REPLACE
        # VIEW refuses that statement outright, and
        # before this leg the apply refused with it —
        # the specimen applies the renamed build
        # through the apply itself and reads the
        # layer back whole.
        acts, statements, bindings = _renamed_corrections_build()
        with mock.patch.object(
            read_refresh, "READ_ACTS", acts
        ), mock.patch.object(
            read_refresh, "READ_STATEMENTS", statements
        ), mock.patch.object(
            read_reads, "_PAGE_BINDINGS", bindings
        ):
            report = domainread.apply_read_layer(self.db)
            self.assertFalse(report["standing"])
            columns = [
                row[0]
                for row in self.db.execute(
                    "SELECT column_name"
                    " FROM information_schema.columns"
                    " WHERE table_name = 'standing_corrections'"
                    " ORDER BY ordinal_position"
                ).fetchall()
            ]
            self.assertEqual(
                columns,
                ["id", "kind", "table", "row_id", "ground",
                 "corrected_moment"],
            )
            # The view reads under its renamed column,
            # its window stands rebuilt over it
            # carrying the same name, and the page
            # read — the binding's consumer — answers
            # over both.
            self.db.execute(
                "SELECT corrected_moment FROM standing_corrections")
            self.db.execute(
                "SELECT corrected_moment"
                " FROM standing_corrections_window")
            page = domainread.read_page_state(self.db)
            self.assertEqual(page["state"]["corrections"], [])
            # The renamed build's own record stands:
            # its re-apply reads the agreement and
            # stands down.
            again = domainread.apply_read_layer(self.db)
            self.assertTrue(again["standing"])
            self.assertEqual(again["executed"], 0)
