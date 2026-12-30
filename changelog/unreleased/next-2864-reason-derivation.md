bump: patch
ship: yes
kind: fixed

The fail reason a watcher derives from a check run's annotations now composes from the titled annotations alone, where any annotation carries a title (issue #2864). The staged specimen of the housed-failure build (PR #2874) read a real board payload back and found the platform's own annotations standing in the same list as the check's — a runner deprecation warning and the bare exit-code failure, both untitled — composed in payload order ahead of the check's words, so the printed reason led with the platform's noise and the cap cut the check's own statement off. A titled annotation is a statement a derivation made under its own name; the reason is composed from those, and the untitled pieces contribute only where no titled piece stands, so a run that states its failure only in the platform's words still reads. The derivation is the one both of the watcher's forms judge with, so the serve's landed reason (PR #2874's cure) is cured by the same act.
