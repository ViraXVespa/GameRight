bump: major
ship: yes
kind: fixed

The public state read returns the deployment page's shape, and the prepared document stands behind the publish token (issue #2301). The page served at / and /page reads six fields from /state: the header's journal total (or windowEvents) and worker count, and the worker tree (each desk's worker list, and on a worker its name, open flag, desk, last movement, face line, and open item). A reader without the token now receives that shape and nothing else. A reader presenting the token the write routes already check receives the composition whole, including the presentation, the series, and the panels the page does not draw. A read still notes its sample either way, and a layer that is not ready still answers 503 before either body.
