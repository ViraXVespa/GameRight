from __future__ import annotations

TABLES_AND_HELPERS_ITEMS: tuple[str, ...] = (
    """
    CREATE OR REPLACE FUNCTION signal_line(env jsonb) RETURNS jsonb
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE authored text := env->>'line'; src text; ext text;
    BEGIN
        IF authored IS NOT NULL AND signal_strip(authored) <> '' THEN
            RETURN jsonb_build_object(
                'line', authored, 'line_source', 'authored');
        END IF;
        src := signal_source_text(env->>'summary');
        IF src IS NULL THEN RETURN NULL; END IF;
        ext := signal_extract_line(src);
        IF ext IS NULL THEN RETURN NULL; END IF;
        RETURN jsonb_build_object('line', ext, 'line_source', 'extracted');
    END $$
    """,
    # ------------------------------------------------------
    # The item reference and title (statefold's item_ref /
    # item_title), and the desk style (desk_style).
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_item_ref(env jsonb) RETURNS jsonb
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE
        r jsonb := coalesce(env->'refs', '{}'::jsonb);
        job_id text := r->>'job_id';
        issue text; has bool; iss text; inum bigint;
        iref text; repo text; num bigint; pr jsonb; issn jsonb; short text;
    BEGIN
        IF job_id IS NOT NULL AND job_id <> '' THEN
            issue := r->>'issue';
            has := issue IS NOT NULL AND position('#' in issue) > 1;
            iss := CASE WHEN has THEN split_part(issue, '#', 1) ELSE '' END;
            inum := CASE WHEN has
                         THEN signal_parse_int(split_part(issue, '#', 2)) END;
            RETURN jsonb_build_object(
                'kind', 'job',
                'key', 'job:' || coalesce(r->>'feeder_entry', job_id),
                'repo', iss,
                'number', CASE WHEN inum IS NULL OR inum = 0
                               THEN NULL ELSE inum END,
                'url', '', 'title', coalesce(r->>'job_title', ''));
        END IF;
        iref := r->>'issue_ref';
        IF iref IS NOT NULL AND position('#' in iref) > 1 THEN
            repo := split_part(iref, '#', 1);
            num := signal_parse_int(split_part(iref, '#', 2));
            IF repo <> '' AND num IS NOT NULL THEN
                RETURN jsonb_build_object(
                    'kind', 'issue', 'key', repo || '#' || num,
                    'repo', repo, 'number', num,
                    'url', 'https://github.com/ViraXVespa/' || repo
                           || '/issues/' || num,
                    'title', '');
            END IF;
        END IF;
        pr := r->'pr';
        IF pr IS NOT NULL AND jsonb_typeof(pr) = 'number' THEN
            short := signal_short_repo(env->>'repo');
            RETURN jsonb_build_object(
                'kind', 'pr', 'key', short || '#' || signal_num_text(pr),
                'repo', short, 'number', (pr #>> '{}')::numeric,
                'url', coalesce(r->>'url', ''), 'title', '');
        END IF;
        issn := r->'issue';
        IF issn IS NOT NULL AND jsonb_typeof(issn) = 'number' THEN
            short := signal_short_repo(env->>'repo');
            RETURN jsonb_build_object(
                'kind', 'issue', 'key', short || '#' || signal_num_text(issn),
                'repo', short, 'number', (issn #>> '{}')::numeric,
                'url', coalesce(r->>'url', ''), 'title', '');
        END IF;
        RETURN NULL;
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_item_title(summary text) RETURNS text
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE s text := coalesce(summary, ''); m text[];
    BEGIN
        IF s ~ '^(Issue|PR) #[0-9]+ ' AND position(' — ' in s) > 0 THEN
            RETURN substr(s, position(' — ' in s) + 3);
        END IF;
        m := regexp_match(s, '^[^ ]+#[0-9]+ (PR |Issue )?opened: (.+)$');
        IF m IS NOT NULL THEN RETURN m[2]; END IF;
        RETURN '';
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_desk_style(nm text) RETURNS jsonb
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE h bigint := 0; i int; hues int[] := ARRAY[96, 282, 24, 198, 348, 130];
    BEGIN
        IF nm ~* 'orchestrator|main' THEN
            RETURN '{"label":"Orchestrator","h":45,"s":72,"l":46,"shape":"circle","ord":0}'::jsonb;
        ELSIF nm ~* 'depthdriver|\\yhq\\y' THEN
            RETURN '{"label":"DepthDriver","h":18,"s":82,"l":46,"shape":"square","ord":1}'::jsonb;
        ELSIF nm ~* 'gameright' THEN
            RETURN '{"label":"GameRight","h":152,"s":52,"l":40,"shape":"square","ord":2}'::jsonb;
        ELSIF nm ~* 'whatdwellsbelow|wdb' THEN
            RETURN '{"label":"WhatDwellsBelow","h":252,"s":45,"l":62,"shape":"square","ord":3}'::jsonb;
        ELSIF nm ~* 'market' THEN
            RETURN '{"label":"Marketing","h":332,"s":52,"l":52,"shape":"square","ord":4}'::jsonb;
        ELSIF nm ~* 'critic' THEN
            RETURN '{"label":"The Critic","h":210,"s":62,"l":48,"shape":"square","ord":5}'::jsonb;
        ELSIF nm ~* 'street' THEN
            RETURN '{"label":"Man on the Street","h":220,"s":10,"l":62,"shape":"square","ord":6}'::jsonb;
        ELSIF nm ~* 'grok' THEN
            RETURN '{"label":"Grok","h":184,"s":72,"l":36,"shape":"square","ord":7}'::jsonb;
        END IF;
        FOR i IN 1 .. length(nm) LOOP
            h := (h * 31 + ascii(substr(nm, i, 1))) % 4294967296;
        END LOOP;
        RETURN jsonb_build_object('label', nm, 'h', hues[(h % 6)::int + 1],
                                  's', 45, 'l', 48, 'shape', 'square',
                                  'ord', 8);
    END $$
    """,
)
