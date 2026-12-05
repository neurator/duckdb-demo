# Notebook integration tests

These tests execute the notebooks in order, each in a fresh Jupyter kernel:

1. `nyc_taxi_dlt_ingestion.ipynb`
2. `duckdb_analytic_exploration.ipynb`
3. `ducklake_demonstration.ipynb`

The runner executes copies in a temporary `duckdb-demo-dev` directory. This
matches the repository-name check in `setup.py`, keeps generated databases and
other outputs out of the working checkout, and uses a sanitized test
configuration rather than copying local credentials.

Install the project and test dependencies, then run the suite from the
repository root:

```shell
python -m pip install -r requirements.txt nbclient
python -m unittest discover -s tests -p 'test_*.py' -v
```

This is an integration test, not a fast isolated unit test. The ingestion
notebook fetches data from NYC Open Data by default, and the DuckLake notebook
may download the DuckLake DuckDB extension on its first run. A working
`python3` Jupyter kernel and internet access are therefore required. Each
notebook must finish successfully before the next one starts.

Results are written to [`test_results.log`](test_results.log). Running the
suite replaces the prepared log with the latest run's statuses.
