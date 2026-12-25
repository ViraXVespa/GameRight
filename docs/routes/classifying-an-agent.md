## Classifying an agent

Answer the four questions, in plain words: *Where does it
run? Can it edit a checkout where it runs — or only propose
changes — or only emit artefacts for someone else to apply?
Does it run the project's tools itself, or does a host run
them and paste results back? What is still there when it
wakes up again?*

An agent whose answers match a preset takes that preset.
An agent whose answers match no preset is a **custom
vector**: the four values are declared as data (below), its
protocol reuses the nearest preset's language — the preset
differing on the fewest capabilities — with the differing
capabilities substituted, and for bundled skills it
consumes the nearest preset's skills. The read does the
classification for you:

```sh
gameright doc routes --reach local --code propose \
    --execution full --persistence workspace
```
