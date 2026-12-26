# Tidepool

A field-data toolkit for tide-pool surveys (Python 3.11+,
standard library only). Surveyors register pools, record species
counts per pool, and export the survey as CSV or JSON.

Layout:

- `src/tidepool/pool.py` — the pool registry
- `src/tidepool/samples.py` — the sample log and its statistics
- `src/tidepool/export.py` — the survey CSV and JSON export
- `src/tidepool/cli.py` — the command line
- `tests/` — the project's own test suite (unittest)
- `design/code-map.md` — the map of the areas above

Run the project's tests with the package importable, e.g.
`PYTHONPATH=src python3 -m unittest discover -s tests`.
