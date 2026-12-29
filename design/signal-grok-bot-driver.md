# The Grok Bot Surface Adapter drivers (GR #2250)

Status: current plan
Read when: signal — Grok Bot ingress and egress drivers, POST /observations, HMAC webhook delivery, or automatic setup

Grok Bot environments run outside the house disk, so they cannot be observed through a local session directory. The `grok-bot` surface (`gameright.signal.grokbotdriver`) implements both halves of the Surface Adapter contract (`design/signal-surface-adapter.md`) plus one-command setup for new environments.

## Ingress (`GrokBotIngestion` and `POST /observations`)

- **Bot's standing ingress is the serve's `POST /observations` route** (below): a cloud surface outside the house disk has no feed file a house reader tails, and its observations travel by the route — Bot-fired rows stand in the layer under grok-bot's own source keys by it.
- `GrokBotIngestion(IngestionDriver)` (`surface = "grok-bot"`) reads cursor-tracked JSONL observation feeds (`started`, `finished`, `activity`, `screen`) and normalizes each record through `normalize_observation` — the ingestion driver's form for a feed standing where a house reader can tail it, not Bot's own ingress.
- The domain serve exposes an authenticated `POST /observations` endpoint accepting a single observation object, a JSON list, or `{"observations": [...]}`. It validates through `normalize_observation` and writes directly through `DomainSurfaceSink.append(...)`, stamping `workers.alive` and `last_seen` idempotently on `source_key` (`ON CONFLICT (source_key) DO NOTHING`).
- `gameright signal observe` provides a thin CLI helper that pushes observations to `POST /observations` under the configured surface's credential (`--surface`, else the one configured), taking the serve URL from that configuration. The serve takes the desk from the surface's row in the layer. The serve stamps each observation with the verified surface.

## Egress (`GrokBotRealization` and `deliveries`)

- `GrokBotRealization(RealizationDriver)` turns domain events and `deliveries` rows into `SurfaceNotice` payloads scoped to a desk.
- `sign_webhook_payload` signs each webhook POST with a Stripe-style HMAC-SHA256 header (`X-Grok-Bot-Signature: t=<unix_seconds>,v1=<hex_hmac_sha256>` over `f"{t}.{body}"`), matching Grok Bot's `UpdateRoutine set_sender_secret` verification format.
- `deliver_pending` reads undelivered `deliveries` rows for a desk (including `refs`), POSTs each signed payload to the desk's webhook routine URL, and marks the row delivered on the POST's `2xx` response. Keyed by a persona's address beside its desk's (GR #2271, slice 3), it reads the undelivered rows standing in that persona's name instead — their addressee the key, at the desk the write resolved them to — and posts them the same way, so a routine takes the deliveries addressed to its persona in the persona's own name — **that marking is the delivery's ack: it stands at machinery speed on receipt, before any work the delivery carries is taken up or accepted.**
- The domain serve sends the wake itself. A listener thread in the serve's process LISTENs on the domain channel `gameright_domain`, where the `domain_delivery_notify` trigger on `deliveries` fires a `NOTIFY` at commit when a delivery is inserted, and on each such notice re-reads the pending deliveries of every registered persona.
- `deliver_pending` is the read that wake triggers, keyed by the persona's address, never a poll loop. The serve runs it once when its LISTEN stands and again whenever it re-stands a lost connection, as a one-shot drain of rows committed while it was away. Each pending delivery goes to the webhook registered for its addressee persona, so each persona's routine receives only the deliveries addressed to it.
- A persona whose POST does not return `2xx` keeps its rows pending, and the serve tries them again on a backoff timer that stands only while a failure stands (5 s, 15 s, 60 s, then every 300 s). Nothing polls while every wake succeeds.
- Each persona's webhook routine URL and HMAC signing secret stand in the deployment's own `<deployment>/grok-bot-webhooks.json` (mode 0600), beside the serve. `gameright signal grok-bot-webhook --deployment <dir> --persona <key> --webhook-url <url> --secret-file <path>` registers or replaces one persona's entry. The serve reads the file on every pass, so a new registration stands from the next wake; restarting the serve sends that persona's pending deliveries at once.
- `GET /deliveries` returns `refs` alongside `id`, `desk`, `kind`, `summary`, and `created_at`, and `POST /deliveries/ack` accepts an optional `desk` filter for desk-scoped acknowledgement. The ack through that route stands in the same form: on receipt, at machinery speed, before any work — a surface reading its deliveries acks the rows it has received, not the work it has accepted.

## Automatic setup (`gameright signal grok-bot-setup`)

`gameright signal grok-bot-setup --desk <desk> --serve-url <url> [--webhook-url <url>] [--out-dir <dir>] [--secret-file <path>]` generates:

1. A `0600` HMAC signing secret file (preserved if already present; never printed to stdout or written into the JSON bundle).
2. `grok-bot-driver.json`, carrying the serve URLs (`/observations`, `/events`, `/deliveries`, `/deliveries/ack`, `/state`, `/claims`), the Grok Bot webhook routine spec, the surface and verifier headers and sign-in command, and the persona's webhook target config (the `house_relay_target` entry: the webhook URL and secret file the serve's registration takes).
3. The sign-in step for the Grok Bot machine: `gameright signal surface-setup --surface grok-bot --serve-url <url> --client-id <gameright-signal client ID>` writes the surface's configuration and signs in with the `gameright-signal` App. The surface **enrols at its first verified presentation** (GR #2406): the serve records the verifier from the presentation itself — no setup act generates it. Setup prints no enroll line: the `surface enroll` act stands only as the confirmation form an operator may record after the fact, on a row already enrolled ([signal-surface-auth.md](signal-surface-auth.md)).

The HMAC secret stands apart from surface authentication: it signs the house's outbound POSTs in Grok Bot's own format.

## The actuator: the routine takes an ask up in its own firing (GR #2448)

The ack is not the uptake: `deliver_pending`'s marking stands at machinery speed on receipt, before any work the delivery carries is taken up. What takes the work up is the routine itself, under its contract. The setup bundle's routine spec carries the actuation instruction as its `prompt_intent` — `deliveries.actuator_prompt`, generated per desk in the wake prompt's place: a delivery carrying an ask (the adapter piece's ask passage) is the routine's to act on in the firing that received it — begin the work the ask names, and as it begins, write the `started` observation naming the delivery, its source key in the standing form `grok-bot:<the routine's name>:delivery:<the delivery's id>:started`, so the uptake stands on the record beside the ack; the answer stands as the routine's return on the record the delivery names. A delivery carrying no ask is a notice, filed quietly by design. The instruction is the routine's own form, distinct from the desk wake prompt (`deliveries.wake_prompt`), whose posture — a notification, not a dispatch — belongs to the desk wake hooks: the desk's seats take work up under their own standing forms, while the routine *is* the surface's firing, and nothing else fires in its place. An ask the routine never takes up does not stand as a silence: past the standing hour from its ack, with no `started` observation naming it, the delivery stands pictured by the fired condition `delivery-unactuated` in the standing conditions view (the noticing doc, `design/signal-reconciler-condition-responses.md`, carries its response).


Refs: GR #1955, GR #2006, GR #2250, GR #2322.
