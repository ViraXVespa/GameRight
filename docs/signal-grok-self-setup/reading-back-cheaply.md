## Reading back — cheaply

Read against the live domain serve narrowly:

- **Standing state:** `GET <endpoint>/state` (or `GET <endpoint>/state?initial=1`) — the bounded standing state (desks, open workers, counts, each trigger's latest firing) in one small answer. This route is public; no token rides it.
- **Active claims:** `GET <endpoint>/claims` — the standing issue claims with holder and desk.
- **Desk deliveries:** `GET <endpoint>/deliveries?desk=<desk>` with `Authorization: Bearer <publish token>` — returns undelivered rows for your desk including `refs`. Acknowledge only after acting or after a `2xx` webhook wake via `POST <endpoint>/deliveries/ack` with `{"ids": [...], "desk": "<desk>"}`.
- **Push observations:** `POST <endpoint>/observations` (or `gameright signal observe --serve-url <endpoint> --desk <desk> --worker <worker> --kind started|activity|finished|screen`) stamps `workers.alive` and `last_seen` idempotently on `source_key`.

The journal-era `/tail` and `/feed` routes are retired on the domain serve; read from `/state`, `/claims`, and `/deliveries` instead.
