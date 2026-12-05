# DuckDB demo notebooks

## Introduction

This is a small, notebook-based demo of a basic workflow with DuckDB, DuckLake,
and Microsoft's `mssql-python` driver. It explores local CSV and JSON data,
demonstrates joins and Arrow/dataframe interoperability, writes Parquet, and
moves sample records through a DuckLake medallion workflow. The SQL Server
integration is optional; the local examples run without a SQL Server instance.

### Main documentation resources

- **DuckDB:** [Documentation](https://duckdb.org/docs/stable/) and
  [Python client](https://duckdb.org/docs/stable/clients/python/overview.html)
- **DuckDB clients and tools:** [Command-line client](https://duckdb.org/docs/2.0/clients/cli/overview.html)
  and [other language clients and platforms](https://duckdb.org/docs/2.0/clients/overview.html)
- **DuckLake:** [Documentation](https://ducklake.select/docs/stable/) and
  [DuckDB installation](https://ducklake.select/docs/stable/duckdb/installation.html)
- **mssql-python:** [Quickstart](https://learn.microsoft.com/en-us/sql/connect/python/mssql-python/python-sql-driver-mssql-python-quickstart)
  and [Arrow integration](https://learn.microsoft.com/en-us/sql/connect/python/mssql-python/arrow-integration)
- **MotherDuck Web UI:** [Quick tour](https://motherduck.com/docs/getting-started/interfaces/motherduck-quick-tour/)
  and [open the UI](https://app.motherduck.com/) (requires a MotherDuck account)

## Demo contents

- DuckDB SQL over the included CSV and JSON files, including a join.
- Writing and re-reading Parquet.
- Fetching SQL Server results as an Apache Arrow table with `mssql-python`.
- Passing that result to pandas and Polars, then querying all three dataframes
  and the Arrow table from DuckDB.
- Moving the sample files through DuckLake bronze, silver, and gold layers,
  including snapshots and a time-travel read.

The `duckdb_analytic_exploration.ipynb` notebook walks through the same ideas as
an analyst workflow: it inspects source schemas and key overlap before joining.
It writes the joined and summary tables to `output/analytics.duckdb`, and writes
the joined rows to `output/orders.parquet`. Its SQL Server section is skipped
unless `MSSQL_CONNECTION_STRING` is configured.

The `ducklake_demonstration.ipynb` notebook moves the sample data through bronze,
silver, and gold layers. It creates a DuckLake catalog at
`output/medallion_catalog.ducklake` and stores its Parquet files under
`output/medallion_data/`. DuckLake 1.1 requires DuckDB 2.0 or later; the notebook
installs the DuckLake extension the first time it runs.
Generated database, catalog, and Parquet files remain local and are excluded by
`.gitignore`; rerun the notebooks to create them.

## Directory structure

```text
duckdb-demo/
|-- .gitignore
|-- README.md
|-- ai_directives.md
|-- copilot_conversation.md
|-- duckdb_analytic_exploration.ipynb
|-- ducklake_demonstration.ipynb
|-- requirements.txt
|-- data/
|   |-- order_details.json
|   `-- orders.csv
`-- output/  (generated locally; ignored by Git)
```

## Run
Demo config assumes this is stored in your home directory within a Python folder.  "~/Python/duckdb-demo".

Adjust the configuration blocks in the notebooks if you install this in another location.

Create and activate a virtual environment, then install the packages:

```shell
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

Open `duckdb_analytic_exploration.ipynb` in VS Code with the Jupyter extension,
select this virtual environment as the notebook kernel, and run the cells in
order.

For the medallion example, open `ducklake_demonstration.ipynb` and run its cells
in order. On the first run, DuckDB downloads the `ducklake` extension.  Recommended to not run this at the
same time as the other demo to get the ui call to work as expected

Local file exploration works without SQL Server; the notebook skips its
optional SQL Server section unless `MSSQL_CONNECTION_STRING` is configured. The notebook creates
`output/orders.parquet` and persists analysis tables in `output/analytics.duckdb`.

## DuckLake medallion flow

The DuckLake notebook lands the CSV and JSON sources in bronze, joins and cleans
them in silver, then publishes gold aggregates. DuckLake tracks the tables and
snapshots in its catalog while storing table data as Parquet files.

```mermaid
flowchart LR
    CSV["orders.csv"] --> BO["bronze.orders_raw"]
    JSON["order_details.json"] --> BD["bronze.order_details_raw"]
    BO -->|join on order_id| SILVER["silver.orders_enriched<br/>cleaned and typed"]
    BD -->|join on order_id| SILVER
    SILVER --> G1["gold.sales_by_region_product"]
    SILVER --> G2["gold.sales_by_region"]

    BO -. metadata .-> CATALOG["DuckLake catalog<br/>output/medallion_catalog.ducklake"]
    BD -. metadata .-> CATALOG
    SILVER -. metadata .-> CATALOG
    G1 -. metadata .-> CATALOG
    G2 -. metadata .-> CATALOG

    BO -->|Parquet data| FILES["output/medallion_data/<br/>Parquet files"]
    BD -->|Parquet data| FILES
    SILVER -->|Parquet data| FILES
    G1 -->|Parquet data| FILES
    G2 -->|Parquet data| FILES
```
