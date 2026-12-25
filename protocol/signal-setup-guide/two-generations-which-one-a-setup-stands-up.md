## Two generations — which one a setup stands up

The signal system comes in two generations, and a setup
must know which one it is standing up.

- **The domain system is the current generation: the
  signal system a new setup stands up.** A deployment
  stands on it when its `signal setup` declares the domain
  layer with `--domain-init`. The domain layer's home is a
  Postgres database, so the declaration needs
  `--journal-backend postgres` and that database's DSN
  (`--journal-dsn`, or the `GAMERIGHT_DOMAIN_DSN`
  environment variable); setup refuses `--domain-init` on
  a deployment whose database is not Postgres. After the
  lay-down, the setup act's initialization is the
  operator's `gameright signal populate --deployment
  <deployment-dir>`, which stands the domain schema up and
  populates each watched repo. `gameright signal serve`
  then runs the domain serve, whose composition opens no
  journal.
- **The journal form is the prior generation.** Its serve
  stands whole as its own composition and its own process
  — the old system's remaining home, in the deployments
  that have not cut over. A deployment laid down without
  `--domain-init` is this generation: SQLite by default,
  or Postgres when declared.

The walk below, from "What you are standing up" to the
end, and the guided form it uses (`--guided`, a
single-machine deployment on SQLite), stand up the
**journal form**. They stand here whole for the uncut
deployments the prior generation serves, and for a reader
joining one. Standing up the signal system anew means the
domain system above.
