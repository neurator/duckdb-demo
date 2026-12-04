---
document_type: agent_directives
applies_to: this_directory
priority: follow_all_applicable_directives
---

# AI Agent Directives

## 1. Purpose and Scope

Maintain a small educational, notebook-only demo of DuckDB interoperability with
SQL Server and local data files. This is a demonstration project, not a
production application.

Keep the package focused on its requested examples:

- Query SQL Server through Microsoft's `mssql-python` driver.
- Fetch SQL Server results as Apache Arrow, convert them to pandas and Polars,
  and query each representation with DuckDB.
- Query the included CSV and JSON files natively with DuckDB SQL.
- Join the local data and write/read a Parquet file.

Do not add unrelated features, services, frameworks, databases, or scripts unless
the user explicitly requests them.

## 2. Package Map

| Path | Responsibility |
| --- | --- |
| `requirements.txt` | Python dependencies and external SQL Server Express setup links/instructions |
| `README.md` | Human-facing setup and run overview |
| `duckdb_analytic_exploration.ipynb` | Analyst-style, sequential source inspection and join exploration |
| `ducklake_demonstration.ipynb` | DuckLake medallion workflow using bronze, silver, and gold schemas |
| `data/orders.csv` | Small sample order/customer/region dataset |
| `data/order_details.json` | Small sample product/amount dataset |
| `output/orders.parquet` | Generated joined output |
| `output/analytics.duckdb` | Persistent database containing source, joined, and summary tables |
| `output/medallion_catalog.ducklake` | DuckLake metadata catalog |
| `output/medallion_data/` | DuckLake Parquet storage for medallion layer tables |
| `ai_directives.md` | These instructions for AI agents |

Keep the CSV and JSON order identifiers aligned so their join continues to produce
four rows with the supplied sample data.

## 3. Required Behavior

### 3.1 Notebook local-file exploration

- Keep this workflow in notebook cells; do not introduce a standalone script.
- Use DuckDB SQL to read `data/orders.csv` with `read_csv_auto` and
  `data/order_details.json` with `read_json_auto`.
- Join the two sources by `order_id`.
- Write the joined result as Parquet at `output/orders.parquet`, then query the
  output to confirm it can be read.
- Persist source tables, joined results, and summaries in
  `output/analytics.duckdb`.

### 3.2 Notebook exploration

- Keep the notebook as a sequence of explanatory Markdown and exploratory code
  cells; do not refactor it into functions that only wrap output formatting.
- Inspect CSV and JSON schemas and test `order_id` overlap before performing the
  join.
- Persist local analysis outputs to `output/analytics.duckdb` and
  `output/orders.parquet`.
- Only connect to SQL Server or create a server-enriched join when
  `MSSQL_CONNECTION_STRING` is configured. Otherwise, visibly report that the
  optional section was skipped.

### 3.3 DuckLake medallion workflow

- Keep the DuckLake example in `ducklake_demonstration.ipynb`; do not add a
  standalone Python script.
- Require DuckDB 2.0 or later and install/load the `ducklake` extension from the
  notebook.
- Use a local metadata catalog at `output/medallion_catalog.ducklake` and a
  separate Parquet data path at `output/medallion_data/`.
- Preserve the bronze source records, clean and join them in silver using
  `order_id`, and publish aggregates in gold.
- Keep data inlining disabled in this small demo so the output visibly contains
  Parquet files.
- Demonstrate DuckLake snapshots and a time-travel read.

### 3.4 SQL Server and dataframe examples

- Use the `mssql-python` package (`import mssql_python`); do not substitute a
  different SQL Server driver without an explicit request.
- Read the connection string only from `MSSQL_CONNECTION_STRING`. Never hard-code,
  print, commit, or otherwise expose credentials.
- Keep the SQL example read-only and self-contained using its `VALUES` rows. It
  must not require creating a database, table, or sample schema.
- Fetch the result with the driver's Arrow cursor API, `cursor.arrow()`.
- Convert that Arrow table to pandas and Polars, then demonstrate DuckDB queries
  over the Arrow table and both dataframe objects.
- Do not silently skip a configured SQL Server failure. When the connection
  string is missing, skip the optional SQL Server section with a clear message.

### 3.5 SQL Server setup and security

- Treat SQL Server Express as an external prerequisite; it is not installed by
  `pip install -r requirements.txt`.
- Keep authoritative Express downloads, platform setup notes, and connection
  examples in `requirements.txt`; keep hyperlinks current if setup instructions
  are changed.
- `TrustServerCertificate=yes` is only an example for local development. Do not
  present it as suitable for shared or production deployments.
- Do not store `.env` files, passwords, connection strings, or other credentials
  in the archive.

## 4. Change Constraints

- Do not add a standalone Python demo script unless the user asks to change the
  notebook-only structure.
- Make minimal, task-focused changes and preserve existing output behavior where
  possible.
- Add dependencies only when required by a requested capability; update
  `requirements.txt` and explain the need in the documentation.
- Do not package virtual environments, caches, bytecode, credentials, or
  generated Parquet output. Keep the requested DuckDB database in the project
  output directory.
- Do not modify the previously generated ZIP unless the user asks for an updated
  archive.

## 5. Validation Procedure

Run commands from the demo directory, with the project's Python environment
activated:

1. Install declared dependencies when needed:
   `python -m pip install -r requirements.txt`
2. Execute the notebook cells in order and confirm that
   `output/analytics.duckdb` contains the local analysis tables.
3. Execute `ducklake_demonstration.ipynb` and confirm that the DuckLake catalog
   and Parquet files are created.
4. If a configured SQL Server Express instance is available, verify the optional
   integration. Otherwise, confirm the notebook reports that it was skipped.

Report clearly when SQL Server integration was not run because no live instance or
connection string was available. Do not claim that part was tested based only on
the local examples.
