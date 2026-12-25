from __future__ import annotations

FACTS_AND_WALKS_STAGE: tuple[str, ...] = (

    # ------------------------------------------------------
    # The staged derivations (GR #1300): the window's facts
    # and walks, materialized once per (head, window) in
    # session temp tables. The first consumer to arrive at
    # a head stages them; every other consumer of the same
    # call reads the staged rows instead of re-deriving —
    # one facts pass, one lifecycle walk, one item walk,
    # one GPU walk per record, however many reads the
    # record's assembly makes. A later call at another head
    # or window re-stages. The tables are the session's
    # own, so concurrent readers on other sessions stage
    # their own.
    #
    # The staged family is volatile by necessity (GR
    # #1300): a STABLE function's statements read under
    # its caller's snapshot — for the record call, a
    # snapshot taken before the stage stood — so a STABLE
    # consumer reads the staged tables as empty on the
    # first call of a session and correct on the second.
    # Volatile statements take a fresh snapshot each, and
    # see the stage their own call stood up.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_stage(
        p_max_seq bigint, p_since double precision)
    RETURNS void LANGUAGE plpgsql AS $$
    DECLARE
        staged boolean := false;
        ev_r record;
        lc_state jsonb := '{}'::jsonb;
        lc_res jsonb;
        it_state jsonb := NULL;
        it_key text := NULL;
        gpu_state jsonb :=
            '{"jobs":{},"order":[],"alias":{},"idle":null,'
            '"queueRead":null}'::jsonb;
    BEGIN
        -- The existence read stands alone, ahead of the
        -- keyed read: a statement that names the table is
        -- planned whole, so the guarded form would fail its
        -- plan on a session that has not staged yet.
        IF to_regclass('sv_stage_key') IS NOT NULL THEN
            SELECT EXISTS (SELECT 1 FROM sv_stage_key
                           WHERE max_seq = p_max_seq
                             AND since = p_since) INTO staged;
        END IF;
        IF staged THEN
            RETURN;
        END IF;
        DROP TABLE IF EXISTS sv_facts;
        DROP TABLE IF EXISTS sv_lc_steps;
        DROP TABLE IF EXISTS sv_item_steps;
        DROP TABLE IF EXISTS sv_gpu_state;
        DROP TABLE IF EXISTS sv_stage_key;
        CREATE TEMP TABLE sv_stage_key AS
            SELECT p_max_seq AS max_seq, p_since AS since;
        CREATE TEMP TABLE sv_facts AS
            SELECT * FROM signal_facts(p_max_seq, p_since);
        -- The walks, as loops over the staged facts (GR
        -- #1300): the recursive-CTE form rescanned its
        -- whole event CTE on every step — quadratic in the
        -- walk's length. A loop over the ordered rows
        -- carries the fold's state from step to step
        -- directly, one step call per event.
        CREATE TEMP TABLE sv_lc_ev AS
            SELECT f.*, f.desk || '|' || f.worker AS wkey,
                   row_number() OVER (
                       ORDER BY f.desk, f.worker,
                                f.occurred_at, f.seq) AS rn
            FROM sv_facts f
            WHERE f.worker IS NOT NULL AND f.desk IS NOT NULL
              AND f.ntype IN ('worker started',
                              'worker finished');
        CREATE TEMP TABLE sv_lc_steps (
            worker_key text, desk text, worker text,
            seq bigint, occurred_at double precision,
            state jsonb, open_after int);
        FOR ev_r IN SELECT * FROM sv_lc_ev ORDER BY rn LOOP
            lc_res := signal_lifecycle_step(
                lc_state, ev_r.wkey, ev_r.item_key, ev_r.ntype,
                ev_r.occurred_at * 1000.0, ev_r.phase, ev_r.door,
                coalesce(ev_r.refs->>'readonly', '') = 'true');
            lc_state := lc_res->'state';
            INSERT INTO sv_lc_steps VALUES (
                ev_r.wkey, ev_r.desk, ev_r.worker, ev_r.seq,
                ev_r.occurred_at, lc_res->'state',
                (lc_res->>'open')::int);
        END LOOP;
        DROP TABLE sv_lc_ev;
        CREATE TEMP TABLE sv_item_ev AS
            SELECT f.*, row_number() OVER (
                ORDER BY f.item_key, f.occurred_at, f.seq) AS rn
            FROM sv_facts f
            WHERE f.item_key IS NOT NULL
              AND f.ntype NOT IN ('principal directed',
                              'principal facepalm');
        CREATE TEMP TABLE sv_item_steps (
            item_key text, seq bigint,
            occurred_at double precision, state jsonb);
        FOR ev_r IN SELECT * FROM sv_item_ev ORDER BY rn LOOP
            it_state := signal_item_step(
                CASE WHEN it_key = ev_r.item_key
                     THEN it_state ELSE NULL END, ev_r);
            it_key := ev_r.item_key;
            INSERT INTO sv_item_steps VALUES (
                ev_r.item_key, ev_r.seq, ev_r.occurred_at,
                it_state);
        END LOOP;
        DROP TABLE sv_item_ev;
        CREATE TEMP TABLE sv_gpu_ev AS
            SELECT f.*, row_number() OVER (
                ORDER BY f.occurred_at, f.seq) AS rn
            FROM sv_facts f
            WHERE replace(f.etype, '_', '.') LIKE 'gpu.%';
        FOR ev_r IN SELECT * FROM sv_gpu_ev ORDER BY rn LOOP
            gpu_state := signal_gpu_step(
                gpu_state, ev_r.etype, ev_r.ntype,
                ev_r.occurred_at, ev_r.summary, ev_r.refs);
        END LOOP;
        DROP TABLE sv_gpu_ev;
        CREATE TEMP TABLE sv_gpu_state AS
            SELECT gpu_state AS state;
    END $$
    """,
    # The lifecycle step's signature gains the read-only
    # standing (GR #1455): the seven-argument form a
    # standing deployment may still carry is dropped
    # first, so one form of the step stands.
    """
    DROP FUNCTION IF EXISTS signal_lifecycle_step(
        jsonb, text, text, text, double precision, text, text)
    """,
)
