# DuckDB demo notebooks

## Introduction

This is a small, notebook-based demo of a basic workflow with DuckDB, DuckLake,
NYC Taxi trip data, and Microsoft's `mssql-python` driver. It demonstrates
ingesting public taxi data with dlt, exploring JSON with DuckDB, joining trips
to taxi zones, writing Parquet, and moving records through a DuckLake medallion
workflow. The SQL Server integration is optional; local examples do not require
a SQL Server instance.

### Main documentation resources

- **DuckDB:** [Documentation](https://duckdb.org/docs/stable/), 
  [Python client](https://duckdb.org/docs/stable/clients/python/overview.html),
  [Core Extensions](https://duckdb.org/docs/2.0/core_extensions/overview) and 
  [Python client](https://duckdb.org/docs/stable/clients/python/overview.html) and 
  [DuckDB FAQ](https://duckdb.org/faq)
- **DuckDB clients and tools:** [Command-line client](https://duckdb.org/docs/2.0/clients/cli/overview.html)
  and [other language clients and platforms](https://duckdb.org/docs/2.0/clients/overview.html)
- **DuckLake:** [Documentation](https://ducklake.select/docs/stable/) ,
  [DuckDB installation](https://ducklake.select/docs/stable/duckdb/installation.html) and
  [Awesome Ducklake repo](https://github.com/esadek/awesome-ducklake)
- **mssql-python:** [Quickstart](https://learn.microsoft.com/en-us/sql/connect/python/mssql-python/python-sql-driver-mssql-python-quickstart)
  and [Arrow integration](https://learn.microsoft.com/en-us/sql/connect/python/mssql-python/arrow-integration)
- **MotherDuck Web UI:** [builtin UI extension](https://duckdb.org/docs/2.0/core_extensions/ui) and [Quick tour of full product](https://motherduck.com/docs/getting-started/interfaces/motherduck-quick-tour/) (requires subscription)

## Demo contents

- Ingest a small Yellow Taxi trip sample and taxi-zone reference data from NYC
  Open Data using dlt's REST API source; save the results as local JSON Lines.
- DuckDB SQL over taxi trip and zone JSON Lines, including zone joins and
  borough/payment summaries.
- Inspect inferred JSON types with `DESCRIBE` and demonstrate DuckDB-friendly
  SQL such as alias reuse and `GROUP BY ALL`.
- A minute-grain datetime dimension with useful date and time buckets, exported as
  `data/nyc_taxi/dates.csv`.
- Writing and re-reading Parquet.
- Generating the datetime dimension in SQL Server or DuckDB, then converting its
  Arrow result to pandas and Polars and querying each representation with
  DuckDB.
- Moving the sample files through DuckLake bronze, silver, and gold layers,
  including snapshots and a time-travel read.

The `nyc_taxi_dlt_ingestion.ipynb` notebook is the primary public-data workflow.
Two small JSON Lines snapshots are included in `data/nyc_taxi/` for immediate
offline exploration. Run the notebook to retrieve 1,000 Yellow Taxi trips from
January 1, 2023 and up to 300 taxi-zone records through the NYC Open Data API.
The included snapshots contain 1,000 trips and 263 zone records (1,263 rows
total). Fresh output is checked to contain at least 1,000 and no more than
10,000 rows; dlt writes fresh JSON Lines files under a run-specific folder in
the ignored `data/nyc_taxi/dlt_output/`; the notebook reads that run's files
with DuckDB, joins pickup zones, and persists the exploration in
`output/nyc_taxi_analytics.duckdb`. The trip sample is intentionally small and
is not a full TLC trip-data download.

The `duckdb_analytic_exploration.ipynb` notebook walks through the same ideas as
an analyst workflow using the taxi JSONL samples: it inspects schemas, joins
trips to pickup/drop-off zones, and saves summaries in
`output/analytics.duckdb`. It creates a UTC minute-grain datetime dimension
from the earliest pickup through the latest dropoff, inclusive, and writes
`data/nyc_taxi/dates.csv`. It first attempts a SQL Server connection using
`mssql_connection_string` from `config.toml`; if the connection fails, DuckDB
generates the same dimension. The SQL Server query receives the bounds as
parameters and uses a recursive CTE; DuckDB derives the bounds from the typed
trip table. The SQL source paths are configured in `config.toml` and loaded by
`setup.py` so the notebook can execute the selected engine-specific artifact.
The notebook also writes `output/yellow_taxi_trips_enriched.parquet`. The local
examples do not require SQL Server.

The `ducklake_demonstration.ipynb` notebook moves the sample data through bronze,
silver, and gold layers. It creates a DuckLake catalog at
`output/medallion_catalog.ducklake` and stores its Parquet files under
`output/medallion_data/`. DuckLake 1.1 requires DuckDB 2.0 or later; the notebook
installs the DuckLake extension the first time it runs.
Generated database, catalog, and Parquet files remain local and are excluded by
`.gitignore`; rerun the notebooks to create them.

## Architecture (C4-style)

### 1. System context

The demo is a local analytics workspace for a person exploring the included NYC
Taxi data and the integrated SQL and lakehouse technologies. It may retrieve
fresh source data from the public NYC Open Data APIs and can optionally use a
SQL Server instance for datetime-dimension generation.

```mermaid
flowchart LR
    analyst["Analyst<br/>[Person]<br/>Runs notebooks and inspects outputs"]

    subgraph demo["DuckDB Demo Workspace"]
        system["Local analytics demo<br/>[Software System]<br/>Ingests, analyzes, and transforms NYC Taxi data"]
    end

    nyc["NYC Open Data<br/>[External System]<br/>Yellow Taxi trips and taxi zones"]
    sqlserver["SQL Server<br/>[External System]<br/>Optional datetime-dimension source"]
    filesystem["Local filesystem<br/>[External System]<br/>JSONL, CSV, DuckDB, Parquet, and DuckLake outputs"]

    analyst -->|"opens notebooks and runs cells"| system
    system -->|"requests bounded public-data resources"| nyc
    system -. "uses when configured and reachable" .-> sqlserver
    system <-->|"reads snapshots and writes generated artifacts"| filesystem
```

### 2. Container view

The repository has a notebook-based runtime, rather than a deployed application.
VS Code and Jupyter host the Python containers, `setup.py` provides typed
initializers and shared configuration, and generated data remains in repository
folders.

```mermaid
flowchart TB
    analyst["Analyst<br/>[Person]"]

    subgraph runtime["VS Code / Jupyter runtime"]
        ingestion["NYC Taxi Ingestion Notebook<br/>[Container: Jupyter Notebook]<br/>Retrieves and validates source resources"]
        analytics["Analytics Notebook<br/>[Container: Jupyter Notebook]<br/>Joins, summarizes, and exports results"]
        ducklake["DuckLake Notebook<br/>[Container: Jupyter Notebook]<br/>Builds bronze, silver, and gold layers"]
        setup["setup.py<br/>[Container: Python module]<br/>Validates config and creates typed setups"]
    end

    dlt["dlt REST and filesystem pipeline<br/>[Container: Python library]<br/>Fetches API resources to JSONL"]
    duckdb["DuckDB<br/>[Container: Embedded analytical engine]<br/>Queries JSONL and Parquet"]
    lake["DuckLake extension<br/>[Container: DuckDB extension]<br/>Manages catalog metadata and snapshots"]

    nyc["NYC Open Data APIs<br/>[External System]"]
    sqlserver["SQL Server<br/>[External System]<br/>Optional"]
    config["config.toml / SQL source files<br/>[File]"]
    input["data/nyc_taxi/*.jsonl and *.csv<br/>[File storage]"]
    output["output/<br/>[File storage]<br/>DuckDB, Parquet, catalog, and medallion data"]

    analyst -->|"runs cells"| ingestion
    analyst -->|"runs cells"| analytics
    analyst -->|"runs cells"| ducklake

    ingestion --> setup
    analytics --> setup
    ducklake --> setup
    setup --> config

    ingestion --> dlt
    dlt --> nyc
    dlt -->|"writes run-specific JSONL"| input
    input -->|"read_json_auto / read_csv_auto"| duckdb
    ingestion -->|"persists inspected tables"| duckdb

    input -->|"read JSON/CSV sources"| analytics
    analytics --> duckdb
    analytics -. "queries datetime bounds" .-> sqlserver
    duckdb -->|"writes analytics database and Parquet"| output

    input -->|"lands bronze sources"| ducklake
    ducklake --> lake
    lake --> duckdb
    lake -->|"stores metadata"| output
    lake -->|"stores table Parquet"| output
```

### 3. Component view

The component boundaries below correspond to the notebooks and helpers used
directly by this repository. SQL Server is a fallback path; local DuckDB
execution is the default for reproducible examples.

```mermaid
flowchart LR
    subgraph setup["setup.py"]
        config["Configuration loader"]
        analyticsSetup["Analytics initializer"]
        ingestionSetup["Ingestion initializer"]
        lakeSetup["DuckLake initializer"]
    end

    subgraph ingestion["nyc_taxi_dlt_ingestion.ipynb"]
        source["REST API source"]
        validation["Row-count validation"]
        jsonscan["JSONL schema and join scan"]
    end

    subgraph analytics["duckdb_analytic_exploration.ipynb"]
        schema["Schema inspection"]
        joins["Trip and zone joins"]
        datetime["Datetime-dimension generator"]
        export["DuckDB and Parquet export"]
    end

    subgraph lakehouse["ducklake_demonstration.ipynb"]
        bronze["Bronze landing"]
        silver["Silver joins and quality"]
        gold["Gold aggregations"]
        snapshot["Snapshot and time-travel reads"]
    end

    nyc["NYC APIs"] --> source
    source -->|"dlt filesystem destination"| jsonl["JSONL data"]
    source --> validation
    jsonl --> jsonscan
    jsonscan -->|"trip and zone tables"| analyticsDb["nyc_taxi_analytics.duckdb"]

    config --> ingestionSetup
    config --> analyticsSetup
    config --> lakeSetup

    jsonl --> schema
    schema --> joins
    joins --> export
    datetime -->|"UTC minute spine"| joins
    sqlserver["SQL Server"] -. "optional result" .-> datetime
    ducksql["DuckDB SQL fallback"] --> datetime
    export --> analyticsDb
    export -->|"enriched trips"| parquet["yellow_taxi_trips_enriched.parquet"]

    jsonl --> bronze
    csv["dates.csv"] --> bronze
    bronze -->|"typed and joined"| silver
    silver --> gold
    bronze --> snapshot
    lakeCatalog["medallion_catalog.ducklake"] --> snapshot
    lakeData["medallion_data/**/*.parquet"] --> snapshot
```

## Directory structure

```text
duckdb-demo/
|-- .gitignore
|-- README.md
|-- ai_directives.md
|-- copilot_conversation.md
|-- nyc_taxi_dlt_ingestion.ipynb
|-- duckdb_analytic_exploration.ipynb
|-- ducklake_demonstration.ipynb
|-- requirements.txt
|-- setup.py  (shared typed notebook setup initializers)
|-- config.toml  (demo settings; keep credentials out of commits)
|-- secrets.toml  (workflow-only; ignored by Git and not used by the demo)
|-- ducksql/
|   `-- datetime_generation.sql  (DuckDB datetime dimension)
|-- tsql/
|   `-- datetime_generation.sql  (SQL Server datetime dimension)
|-- data/
|   `-- nyc_taxi/
|       |-- taxi_zones.jsonl  (included API snapshot)
|       |-- yellow_taxi_trips.jsonl  (included API snapshot)
|       |-- dates.csv  (generated minute-grain datetime dimension)
|       `-- dlt_output/  (fresh API pulls; ignored by Git)
`-- output/  (generated locally; ignored by Git)
```

## Run

Create and activate a virtual environment, then install the packages:

```shell
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

Notebook initialization lives in `setup.py`. Each notebook's first code cell
imports its typed initializer (`initialize_analytics`, `initialize_ducklake`,
or `initialize_ingestion`) and explicitly binds the returned setup fields.
This keeps Pylance aware of the names used in later cells. To use the included
Taxi snapshots instead of the API, set `run_api_ingestion = False` inside
`initialize_ingestion()` in `setup.py`.

Set `branch` to `dev` or `main` in the repository-root `config.toml`. The
notebook uses that value to require the corresponding checkout directory:
`dev` expects `duckdb-demo-dev`, and `main` expects `duckdb-demo`. Also set
`mssql_connection_string` to enable the optional SQL Server datetime-generation
path. The actual connection string was not supplied, so the current setting is
blank and the notebook uses its DuckDB fallback until you configure it. Do not
commit or share a populated connection string. `secrets.toml` is an ignored,
workflow-only file; the demo does not read it.

For the NYC Taxi API workflow, open `nyc_taxi_dlt_ingestion.ipynb` and run the
cells in order. Fresh API ingestion requires an internet connection to NYC Open
Data and uses no API credentials for this small sample. The included JSONL
snapshots can be queried directly when offline.

Open `duckdb_analytic_exploration.ipynb` in VS Code with the Jupyter extension,
select this virtual environment as the notebook kernel, and run the cells in
order.

For the medallion example, open `ducklake_demonstration.ipynb` and run its cells
in order. On the first run, DuckDB downloads the `ducklake` extension.  Recommended to not run this at the
same time as the other demo to get the ui call to work as expected

Run the analytics notebook with the repository root as the current working
directory. It validates that directory name against the configured `branch` and
reads SQL Server settings from `config.toml`; it does not use environment
variables.
Local file exploration works without SQL Server. When no SQL Server connection is available, the notebook visibly uses DuckDB to
build the datetime dimension.

## DuckLake medallion flow

The DuckLake notebook lands Yellow Taxi trips, taxi-zone lookup rows, and the
minute-grain datetime CSV in bronze, joins and cleans them in silver, then
publishes gold aggregates. DuckLake tracks the tables and snapshots in its
catalog while storing table data as Parquet files.

```mermaid
flowchart LR
    TRIPS["yellow_taxi_trips.jsonl"] --> BT["bronze.trips_raw"]
    ZONES["taxi_zones.jsonl"] --> BZ["bronze.zones_raw"]
    DATES["dates.csv"] --> BD["bronze.dates_dim"]
    BT -->|pickup/dropoff location IDs| SILVER["silver.trips_enriched<br/>typed and joined"]
    BZ -->|location ID lookup| SILVER
    BT -->|pickup minute| SILVER
    BD -->|minute dimension| SILVER
    SILVER --> G1["gold.trips_by_pickup_minute"]
    SILVER --> G2["gold.trips_by_borough"]

    BT -. metadata .-> CATALOG["DuckLake catalog<br/>output/medallion_catalog.ducklake"]
    BZ -. metadata .-> CATALOG
    BD -. metadata .-> CATALOG
    SILVER -. metadata .-> CATALOG
    G1 -. metadata .-> CATALOG
    G2 -. metadata .-> CATALOG

    BT -->|Parquet data| FILES["output/medallion_data/<br/>Parquet files"]
    BZ -->|Parquet data| FILES
    BD -->|Parquet data| FILES
    SILVER -->|Parquet data| FILES
```

## Technology and data references

- **Python:** [Language documentation](https://docs.python.org/3/) and
  [typing](https://docs.python.org/3/library/typing.html)
- **DuckLake:** [Project documentation](https://ducklake.select/docs/stable/) and
  [DuckDB usage](https://ducklake.select/docs/stable/duckdb/introduction.html)
- **dlt:** [Documentation](https://dlthub.com/docs/intro),
  [REST API source](https://dlthub.com/docs/dlt-ecosystem/verified-sources/rest_api),
  and [filesystem destination](https://dlthub.com/docs/dlt-ecosystem/destinations/filesystem)
- **Jupyter and IPython:** [Jupyter documentation](https://docs.jupyter.org/en/latest/),
  [Jupyter notebooks in VS Code](https://code.visualstudio.com/docs/datascience/jupyter-notebooks),
  [IPython](https://ipython.readthedocs.io/en/stable/), and
  [IPython kernel](https://ipykernel.readthedocs.io/en/stable/)
- **DataFrame and columnar tools:** [pandas](https://pandas.pydata.org/docs/),
  [Polars](https://docs.pola.rs/), and
  [PyArrow](https://arrow.apache.org/docs/python/)
- **Apache Parquet:** [Format documentation](https://parquet.apache.org/docs/)
- **Microsoft SQL Server:** [SQL Server documentation](https://learn.microsoft.com/en-us/sql/sql-server/)
- **NYC Open Data:** [Yellow Taxi Trip Data](https://data.cityofnewyork.us/Transportation/Yellow-Taxi-Trip-Data/4b4i-vvec),
  [NYC Taxi Zones](https://data.cityofnewyork.us/Transportation/NYC-Taxi-Zones/8meu-9t5y),
  and [Socrata API documentation](https://dev.socrata.com/docs/)
- **TOML configuration:** [TOML specification](https://toml.io/en/),
  [Python `tomllib`](https://docs.python.org/3/library/tomllib.html), and
  [`tomli`](https://github.com/hukkin/tomli) for Python 3.10 (builtin to modern Python)
