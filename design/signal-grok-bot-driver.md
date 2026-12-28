# The Grok Bot Surface Adapter drivers (GR #2250)

Status: current plan
Read when: signal — Grok Bot ingress and egress drivers, POST /observations, HMAC webhook delivery, or automatic setup

Grok Bot environments run outside the house disk, so they cannot be observed through a local session directory. The `grok-bot` surface (`gameright.signal.grokbotdriver`) implements both halves of the Surface Adapter contract (`design/signal-surface-adapter.md`) plus one-command setup for new environments.

## Ingress (`GrokBotIngestion` and `POST /observations`)

- `GrokBotIngestion(IngestionDriver)` (`surface = "grok-bot"`) reads cursor-tracked JSONL observation feeds (`started`, `finished`, `activity`, `screen`) and normalizes each record through `normalize_observation`.
- The domain serve exposes an authenticated `POST /observations` endpoint accepting a single observation object, a JSON list, or `{"observations": [...]}`. It validates through `normalize_observation` and writes directly through `DomainSurfaceSink.append(...)`, stamping `workers.alive` and `last_seen` idempotently on `source_key` (`ON CONFLICT (source_key) DO NOTHING`).
- `gameright signal observe` provides a thin CLI helper that pushes observations to `POST /observations` under the configured surface's credential (`--surface`, else the one configured), taking the serve URL from that configuration. The serve takes the desk from the surface's row in the layer. The serve stamps each observation with the verified surface.

## Egress (`GrokBotRealization` and `deliveries`)

- `GrokBotRealization(RealizationDriver)` turns domain events and `deliveries` rows into `SurfaceNotice` payloads scoped to a desk.
- `sign_webhook_payload` signs each webhook POST with a Stripe-style HMAC-SHA256 header (`X-Grok-Bot-Signature: t=<unix_seconds>,v1=<hex_hmac_sha256>` over `f"{t}.{body}"`), matching Grok Bot's `UpdateRoutine set_sender_secret` verification format.
- `deliver_pending` reads undelivered `deliveries` rows for a desk (including `refs`), POSTs each signed payload to the desk's webhook routine URL, and marks the row delivered **only after** a `2xx` response.
- The house-side egress relay wakes on the Postgres presentation channel `gameright_presentation`: the existing `domainread_notify` trigger on `deliveries` fires a `NOTIFY` there when a `deliveries` transaction commits, and the relay LISTENs on that channel and blocks on the notify stream until the notice arrives.
- `deliver_pending` is the read that wake triggers, never a poll loop. The relay runs `deliver_pending` once on connect and again on reconnect, as a one-shot drain of rows committed while it was offline; any five-second interval in the relay is only its reconnect backoff after an error, not a polling cycle.
- `GET /deliveries` returns `refs` alongside `id`, `desk`, `kind`, `summary`, and `created_at`, and `POST /deliveries/ack` accepts an optional `desk` filter for desk-scoped acknowledgement.

## Automatic setup (`gameright signal grok-bot-setup`)

`gameright signal grok-bot-setup --desk <desk> --serve-url <url> [--webhook-url <url>] [--out-dir <dir>] [--secret-file <path>]` generates:

1. A `0600` HMAC signing secret file (preserved if already present; never printed to stdout or written into the JSON bundle).
2. `grok-bot-driver.json`, carrying the serve URLs (`/observations`, `/events`, `/deliveries`, `/deliveries/ack`, `/state`, `/claims`), the Grok Bot webhook routine spec, the surface and verifier headers and sign-in command, and the house-side relay target config.
3. The sign-in step for the Grok Bot machine: `gameright signal surface-setup --surface grok-bot --serve-url <url> --client-id <gameright-signal client ID>`, which signs in with the `gameright-signal` App and generates Grok Bot's verifier ([signal-surface-auth.md](signal-surface-auth.md)).

The HMAC secret stands apart from surface authentication: it signs the house's outbound POSTs in Grok Bot's own format.

Refs: GR #1955, GR #2006, GR #2250, GR #2322.
