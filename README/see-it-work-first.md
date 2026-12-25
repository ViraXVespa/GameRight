## See it work first

[examples/sample-project/](https://github.com/ViraXVespa/GameRight/tree/main/examples/sample-project/) is a tiny
fictional game project whose paperwork is kept the GameRight
way. Clone this repo, `pip install --upgrade gameright`, and run these
three commands in that folder:

```
gameright prove contracts
gameright prove load-graph --root .
gameright doc roadmap check
```

The tool checks itself, the project's routing checks itself,
and the plan checks itself — each ends in a plain
`RESULT PASS`. Two minutes, nothing of yours at risk.
