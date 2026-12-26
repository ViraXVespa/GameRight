## Two generations — which one a setup stands up

The signal system came in two generations. Only one of
them stands up now.

- **The domain system is the generation a setup stands
  up.** A deployment stands on it when its `signal
  setup` declares the domain layer with
  `--domain-init`. The domain layer's home is a
  Postgres database, named by its DSN (the
  `GAMERIGHT_DOMAIN_DSN` environment variable); setup
  refuses `--domain-init` on a deployment whose
  database is not Postgres. After the lay-down, the
  setup act's initialization is the operator's
  `gameright signal populate --deployment
  <deployment-dir>`, which stands the domain schema up
  and populates each watched repo. `gameright signal
  serve` then runs the domain serve, whose composition
  opens no journal.
- **The journal form is the prior generation, and its
  serve is retired.** It stood whole as its own
  composition and its own process, the old system's
  home in the deployments that had not cut over, until
  the Author retired the composition (GR #2024):
  GameRight's serve supports domain deployments only.
  A deployment laid down without `--domain-init` is
  not served in the old form — the serve command
  refuses it, in contract form, and names the domain
  declaration as the road in.

The walk below, from "What you are standing up" to the
end, and the guided form it uses (`--guided`, a
single-machine deployment on SQLite), stand up the
**journal form**. They stand here whole as that
generation's record — for a reader joining one of its
deployments' history, and for the account of what the
domain system replaced. Standing up the signal system
anew means the domain system above.
