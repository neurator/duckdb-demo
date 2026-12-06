# Standard library: https://docs.python.org/3/library/importlib.html
# Dataclasses: https://docs.python.org/3/library/dataclasses.html
# Date/time and timezone utilities: https://docs.python.org/3/library/datetime.html
# Filesystem paths: https://docs.python.org/3/library/pathlib.html
# Type annotations: https://docs.python.org/3/library/typing.html
# DuckDB Python API: https://duckdb.org/docs/stable/clients/python/overview.html
# TOML parsing: https://docs.python.org/3/library/tomllib.html
# tomli backport for Python 3.10: https://github.com/hukkin/tomli
import importlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = importlib.import_module("tomli")


@dataclass(frozen=True)
class ProjectSetup:
    project_dir: Path
    config_file: Path
    config: dict[str, Any]
    configured_branch: str


@dataclass(frozen=True)
class AnalyticsSetup(ProjectSetup):
    mssql_connection_string: str
    ducksql_datetime_sql_file: Path
    tsql_datetime_sql_file: Path
    ducksql_datetime_sql: str
    tsql_datetime_sql: str
    data_dir: Path
    trips_file: Path
    zones_file: Path
    dates_file: Path
    output_dir: Path
    parquet_file: Path
    database_file: Path
    trips_sql_path: str
    zones_sql_path: str
    dates_sql_path: str
    parquet_sql_path: str
    duck_conn: duckdb.DuckDBPyConnection


@dataclass(frozen=True)
class DuckLakeSetup(ProjectSetup):
    output_dir: Path
    ducklake_catalog: Path
    ducklake_data: Path
    data_dir: Path
    trips_file: Path
    zones_file: Path
    dates_file: Path
    catalog_sql_path: str
    data_sql_path: str
    trips_sql_path: str
    zones_sql_path: str
    dates_sql_path: str
    duck_conn: duckdb.DuckDBPyConnection


@dataclass(frozen=True)
class IngestionSetup(ProjectSetup):
    data_dir: Path
    dlt_output_dir: Path
    run_id: str
    run_output_dir: Path
    minimum_total_rows: int
    maximum_total_rows: int
    taxi_zone_row_limit: int
    yellow_taxi_row_limit: int
    run_api_ingestion: bool
    database_file: Path
    duck_conn: duckdb.DuckDBPyConnection


def _load_project_setup() -> ProjectSetup:
    project_dir = Path.cwd().resolve()
    config_file = project_dir / "config.toml"
    if not config_file.is_file():
        raise FileNotFoundError(f"Missing repository configuration file: {config_file}")
    with config_file.open("rb") as config_stream:
        config = tomllib.load(config_stream)

    branch_directory_names = {"main": "duckdb-demo", "dev": "duckdb-demo-dev"}
    configured_branch = config.get("branch")
    if not isinstance(configured_branch, str) or configured_branch not in branch_directory_names:
        raise ValueError("config.toml must define branch as either 'main' or 'dev'.")
    repository_dir_name = branch_directory_names[configured_branch]
    if project_dir.name != repository_dir_name:
        raise RuntimeError(
            f"Configured branch {configured_branch!r} expects the "
            f"{repository_dir_name!r} repository root; "
            f"current working directory is {str(project_dir)!r}."
        )

    return ProjectSetup(
        project_dir=project_dir,
        config_file=config_file,
        config=config,
        configured_branch=configured_branch,
    )


def quote_sql_path(path: Path) -> str:
    return path.as_posix().replace("'", "''")


def initialize_analytics() -> AnalyticsSetup:
    project = _load_project_setup()
    mssql_connection_string = project.config.get("mssql_connection_string")
    if not isinstance(mssql_connection_string, str):
        raise ValueError("config.toml must define mssql_connection_string as a string.")
    mssql_connection_string = mssql_connection_string.strip()

    configured_sql_sources = project.config.get("sql_sources")
    if not isinstance(configured_sql_sources, dict):
        raise ValueError("config.toml must define a [sql_sources] table.")
    sql_source_files: dict[str, Path] = {}
    for source_name in ("ducksql_datetime", "tsql_datetime"):
        configured_path = configured_sql_sources.get(source_name)
        if not isinstance(configured_path, str) or not configured_path.strip():
            raise ValueError(
                f"config.toml must define sql_sources.{source_name} as a file path."
            )
        relative_path = Path(configured_path)
        if relative_path.is_absolute():
            raise ValueError(f"sql_sources.{source_name} must be a relative path.")
        source_file = (project.project_dir / relative_path).resolve()
        if project.project_dir not in source_file.parents:
            raise ValueError(f"sql_sources.{source_name} must resolve inside the repository.")
        if not source_file.is_file():
            raise FileNotFoundError(f"Configured SQL source file does not exist: {source_file}")
        sql_source_files[source_name] = source_file

    # Keep engine-specific SQL as separate artifacts and load it once for the notebook.
    sql_source_text = {
        source_name: source_file.read_text(encoding="utf-8")
        for source_name, source_file in sql_source_files.items()
    }

    data_dir = project.project_dir / "data" / "nyc_taxi"
    trips_file = data_dir / "yellow_taxi_trips.jsonl"
    zones_file = data_dir / "taxi_zones.jsonl"
    dates_file = data_dir / "dates.csv"
    output_dir = project.project_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    parquet_file = output_dir / "yellow_taxi_trips_enriched.parquet"
    database_file = output_dir / "analytics.duckdb"
    duck_conn = duckdb.connect(str(database_file))

    print(f"Project: {project.project_dir}")
    print(f"Configured branch: {project.configured_branch}")
    print(f"DuckDB database: {database_file}")
    print(f"Included taxi data: {data_dir}")
    return AnalyticsSetup(
        project_dir=project.project_dir,
        config_file=project.config_file,
        config=project.config,
        configured_branch=project.configured_branch,
        mssql_connection_string=mssql_connection_string,
        ducksql_datetime_sql_file=sql_source_files["ducksql_datetime"],
        tsql_datetime_sql_file=sql_source_files["tsql_datetime"],
        ducksql_datetime_sql=sql_source_text["ducksql_datetime"],
        tsql_datetime_sql=sql_source_text["tsql_datetime"],
        data_dir=data_dir,
        trips_file=trips_file,
        zones_file=zones_file,
        dates_file=dates_file,
        output_dir=output_dir,
        parquet_file=parquet_file,
        database_file=database_file,
        trips_sql_path=quote_sql_path(trips_file),
        zones_sql_path=quote_sql_path(zones_file),
        dates_sql_path=quote_sql_path(dates_file),
        parquet_sql_path=quote_sql_path(parquet_file),
        duck_conn=duck_conn,
    )


def initialize_ducklake() -> DuckLakeSetup:
    project = _load_project_setup()
    output_dir = project.project_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    ducklake_catalog = output_dir / "medallion_catalog.ducklake"
    ducklake_data = output_dir / "medallion_data"
    ducklake_data.mkdir(parents=True, exist_ok=True)
    data_dir = project.project_dir / "data" / "nyc_taxi"
    trips_file = data_dir / "yellow_taxi_trips.jsonl"
    zones_file = data_dir / "taxi_zones.jsonl"
    dates_file = data_dir / "dates.csv"
    for source_file in (trips_file, zones_file, dates_file):
        if not source_file.is_file():
            raise FileNotFoundError(f"DuckLake source file does not exist: {source_file}")
    data_sql_path = (ducklake_data.as_posix().rstrip("/") + "/").replace("'", "''")

    duck_conn = duckdb.connect()
    duck_conn.execute("INSTALL ducklake")
    duck_conn.execute("LOAD ducklake")
    duck_conn.execute(
        f"ATTACH 'ducklake:{quote_sql_path(ducklake_catalog)}' AS lake "
        f"(DATA_PATH '{data_sql_path}', DATA_INLINING_ROW_LIMIT 0)"
    )
    for schema_name in ("bronze", "silver", "gold"):
        duck_conn.execute(f"CREATE SCHEMA IF NOT EXISTS lake.{schema_name}")

    print(f"Project: {project.project_dir}")
    print(f"Configured branch: {project.configured_branch}")
    print(f"DuckLake catalog: {ducklake_catalog}")
    print(f"Parquet data path: {ducklake_data}")
    return DuckLakeSetup(
        project_dir=project.project_dir,
        config_file=project.config_file,
        config=project.config,
        configured_branch=project.configured_branch,
        output_dir=output_dir,
        ducklake_catalog=ducklake_catalog,
        ducklake_data=ducklake_data,
        data_dir=data_dir,
        trips_file=trips_file,
        zones_file=zones_file,
        dates_file=dates_file,
        catalog_sql_path=quote_sql_path(ducklake_catalog),
        data_sql_path=data_sql_path,
        trips_sql_path=quote_sql_path(trips_file),
        zones_sql_path=quote_sql_path(zones_file),
        dates_sql_path=quote_sql_path(dates_file),
        duck_conn=duck_conn,
    )


def initialize_ingestion() -> IngestionSetup:
    project = _load_project_setup()
    data_dir = project.project_dir / "data" / "nyc_taxi"
    dlt_output_dir = data_dir / "dlt_output"
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run_output_dir = dlt_output_dir / run_id
    run_output_dir.mkdir(parents=True, exist_ok=True)
    minimum_total_rows = 1_000
    maximum_total_rows = 10_000
    taxi_zone_row_limit = 300
    yellow_taxi_row_limit = minimum_total_rows
    run_api_ingestion = True
    database_file = project.project_dir / "output" / "nyc_taxi_analytics.duckdb"
    database_file.parent.mkdir(parents=True, exist_ok=True)
    duck_conn = duckdb.connect(str(database_file))

    print(f"Project: {project.project_dir}")
    print(f"Configured branch: {project.configured_branch}")
    print(f"dlt output for this run: {run_output_dir}")
    print(f"Required total rows: {minimum_total_rows}-{maximum_total_rows}")
    return IngestionSetup(
        project_dir=project.project_dir,
        config_file=project.config_file,
        config=project.config,
        configured_branch=project.configured_branch,
        data_dir=data_dir,
        dlt_output_dir=dlt_output_dir,
        run_id=run_id,
        run_output_dir=run_output_dir,
        minimum_total_rows=minimum_total_rows,
        maximum_total_rows=maximum_total_rows,
        taxi_zone_row_limit=taxi_zone_row_limit,
        yellow_taxi_row_limit=yellow_taxi_row_limit,
        run_api_ingestion=run_api_ingestion,
        database_file=database_file,
        duck_conn=duck_conn,
    )
