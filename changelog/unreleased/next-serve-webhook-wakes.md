bump: patch
ship: yes
kind: changed

The domain serve sends the Grok Bot personas' signed webhook wakes itself. A listener thread in the serve's process LISTENs on `gameright_domain`, re-reads each registered persona's pending deliveries when a delivery is written, when its LISTEN stands, and when it re-stands a lost connection, and posts each one signed to the webhook registered for its addressee persona, marking it delivered on a `2xx`. A failed post stays pending and is retried on a backoff that stands only while a failure stands. Each persona's webhook URL and signing secret are registered with `gameright signal grok-bot-webhook` in `<deployment>/grok-bot-webhooks.json` (mode 0600). The design and the Surface Adapter passages now describe this serve-sent wake.
