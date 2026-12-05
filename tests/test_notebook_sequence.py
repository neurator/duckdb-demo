"""Execute the project notebooks in dependency order as an integration test."""

from datetime import datetime, timezone
from pathlib import Path
import shutil
import tempfile
import unittest

import nbformat
from nbclient import NotebookClient


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_LOG = Path(__file__).with_name("test_results.log")
NOTEBOOKS = (
    "nyc_taxi_dlt_ingestion.ipynb",
    "duckdb_analytic_exploration.ipynb",
    "ducklake_demonstration.ipynb",
)
INPUT_FILES = (
    Path("data/nyc_taxi/yellow_taxi_trips.jsonl"),
    Path("data/nyc_taxi/taxi_zones.jsonl"),
)
SQL_DIRECTORIES = ("ducksql", "tsql")


def _prepare_execution_copy(destination: Path) -> None:
    """Create the expected dev checkout layout without copying local secrets."""
    destination.mkdir(parents=True)

    for filename in ("setup.py", *NOTEBOOKS):
        shutil.copy2(PROJECT_ROOT / filename, destination / filename)

    for relative_path in INPUT_FILES:
        target = destination / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PROJECT_ROOT / relative_path, target)

    for directory in SQL_DIRECTORIES:
        shutil.copytree(PROJECT_ROOT / directory, destination / directory)

    (destination / "config.toml").write_text(
        'branch = "dev"\n'
        'mssql_connection_string = ""\n'
        "\n"
        "[sql_sources]\n"
        'ducksql_datetime = "ducksql/datetime_generation.sql"\n'
        'tsql_datetime = "tsql/datetime_generation.sql"\n',
        encoding="utf-8",
    )


def _write_results(statuses: dict[str, str], overall: str, started_at: str) -> None:
    lines = [
        "Notebook execution test results",
        f"Started (UTC): {started_at}",
        f"Overall: {overall}",
        "",
    ]
    lines.extend(
        f"{index}. {notebook}: {statuses[notebook]}"
        for index, notebook in enumerate(NOTEBOOKS, start=1)
    )
    RESULTS_LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")


class NotebookSequenceTests(unittest.TestCase):
    def test_notebooks_execute_in_required_order(self) -> None:
        started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        statuses = {notebook: "NOT RUN" for notebook in NOTEBOOKS}
        _write_results(statuses, "RUNNING", started_at)

        with tempfile.TemporaryDirectory(prefix="duckdb-notebook-tests-") as temporary:
            execution_root = Path(temporary) / "duckdb-demo-dev"
            _prepare_execution_copy(execution_root)

            for index, notebook_name in enumerate(NOTEBOOKS):
                statuses[notebook_name] = "RUNNING"
                _write_results(statuses, "RUNNING", started_at)
                notebook_path = execution_root / notebook_name

                try:
                    notebook = nbformat.read(notebook_path, as_version=4)
                    NotebookClient(
                        notebook,
                        timeout=900,
                        kernel_name="python3",
                        resources={"metadata": {"path": str(execution_root)}},
                    ).execute()
                except Exception as error:
                    statuses[notebook_name] = f"FAILED ({type(error).__name__})"
                    for remaining in NOTEBOOKS[index + 1 :]:
                        statuses[remaining] = "NOT RUN (earlier notebook failed)"
                    _write_results(statuses, "FAILED", started_at)
                    self.fail(
                        f"{notebook_name} failed ({type(error).__name__}); "
                        f"see {RESULTS_LOG}"
                    )

                statuses[notebook_name] = "PASSED"
                _write_results(statuses, "RUNNING", started_at)

        _write_results(statuses, "PASSED", started_at)


if __name__ == "__main__":
    unittest.main()
