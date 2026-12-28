# The pieces: the Surface Monitor's domain landing

Status: current plan
Read when: signal — The pieces: the Surface Monitor's domain landing (GR #1957)

  **The Monitor's domain landing (GR #1957)** carries
  the derivation onto the domain layer, where the
  deployment now stands: the Monitor's sink is
  `gameright.signal.domainmonitor`'s domain sink — each
  derived movement lands as one row of the domain
  schema's `surface_observations`, in its own
  transaction, keyed by the movement's own source key
  so the same movement derived twice lands once — and
  the landing writes the worker's liveness onto its
  own row in the same transaction (GR #2239): the
  row stands up under the movement's worker name
  where none stands, and takes the stamp — alive
  where the latest lifecycle movement is no finish,
  last-seen the newest movement's own moment — so a
  seat's being alive stands as a fact on its row,
  written when it was observed, not reconstructed
  by whichever reader comes next; a movement that
  lands no row (its key taken) stamps nothing — and
  the read layer composes each observed worker's
  standing observation (its last movement, its current
  act, its lifecycle state) as the prepared state's
  `surface_observations` member, the member the page's
  dynamic components read: a seat's status as an
  observation, not a stamp. A deployment runner stands
  the Monitor up over the Muse surface's standing
  store beside the domain consumers, on the wake
  GR #1723 settled — the watchdog package's filesystem
  events as the accelerator, the kept cursor as the
  truth, a slow backstop cycle behind both, the first
  cycle a silent baseline. The Grok driver's domain
  form is ``build_grok_monitor`` (GR #2256), riding
  the same sink, and its runner form is
  ``grokmonitor``'s (GR #2327): the feed runner's
  shape over the whole-store read, its frontier —
  the driver cursor and the derivation's scaffolding
  beside it — persisted at the deployment's standing
  place and handed back whole at a restart. That
  store is one surface's own: every lineage in it
  stands under the desk on the surface's ``surfaces``
  row, which the build carries — session ids there are minted
  per session, so no declaration can name a lineage
  root in advance, and a ``sub_contacts`` entry for a
  named root still overrides. Its root sessions are
  the surface's work units under the converted feed —
  the local surface's main session, the author's
  contact, and the queue's headless sessions alike —
  and they derive their own standing (started,
  activity, screen; the store states no end for a
  root, and none is inferred) as the surface's rows,
  under the summary's own title; a session a spawn
  joins derives as its worker, its finish from the
  parent's handoff, exactly as it stood. Egress is the domain
  consumer on ``gameright_domain`` and the wake
  channel: a NOTIFY wakes a re-read. The desk route
  raises a delivery addressed to this surface's own
  desk or to a layer desk it is sitting. The exception
  route raises a wake addressed to the owner by name
  only when its subject stands in this surface's own
  observations. The journal-era realizer is not
  that path.
