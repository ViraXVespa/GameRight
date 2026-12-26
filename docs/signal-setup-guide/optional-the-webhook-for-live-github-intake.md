## Optional — the webhook, for live GitHub intake

Nothing above needs GitHub to flow in on its own: your
Muse publishes its movement, and that is a whole chain.
The webhook is the addition that makes the watched
repo's own movement — issues, pull requests, CI — land in
the same journal without anyone publishing it. Register
it when you want that, on each watched repo, as the
repo's owner:

- **Payload URL:** your endpoint's `/webhooks/github`
  path — reachable by GitHub, which for a local endpoint
  means the transport choice of step 2 stands in front
  of it first.
- **Secret:** the deployment's webhook secret — printed
  by step 2's setup, and standing in `deployment.json`
  as `webhook_secret`.
- **Content type:** `application/json`.
- **Events:** issues, issue_comment, pull_request,
  pull_request_review_comment, check_run.
