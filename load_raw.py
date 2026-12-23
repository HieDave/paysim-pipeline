"""
Step 1 of the pipeline: load the PaySim CSV into DuckDB, unchanged.

The raw table keeps the source column names and values exactly as they came.
All cleaning happens later, in dbt, where it is visible and tested. The only
additions are a row number (the source has no transaction id) and load details.
"""
import os

import duckdb

DB_PATH = os.path.join("warehouse", "paysim.duckdb")

COLUMNS = {
    "step": "INTEGER", "type": "VARCHAR", "amount": "DECIMAL(18,2)",
    "nameOrig": "VARCHAR", "oldbalanceOrg": "DECIMAL(18,2)", "newbalanceOrig": "DECIMAL(18,2)",
    "nameDest": "VARCHAR", "oldbalanceDest": "DECIMAL(18,2)", "newbalanceDest": "DECIMAL(18,2)",
    "isFraud": "INTEGER", "isFlaggedFraud": "INTEGER",
}


def load(csv_path, db_path=DB_PATH):
    if not os.path.exists(csv_path):
        raise SystemExit(f"{csv_path} not found. See data/README.md for the download.")

    with open(csv_path, encoding="utf-8") as f:
        header = [h.strip().strip('"') for h in f.readline().split(",")]
    if header != list(COLUMNS):
        raise SystemExit(f"Unexpected columns in {csv_path}.\n  expected: {list(COLUMNS)}\n  found:    {header}")

    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = duckdb.connect(db_path)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    # Explicit types: a value that doesn't fit stops the load instead of slipping through
    con.execute(
        f"""
        CREATE OR REPLACE TABLE raw.paysim_transactions AS
        SELECT row_number() OVER () AS source_row, *,
               ? AS source_file, current_timestamp AS loaded_at
        FROM read_csv(?, header = true, columns = {COLUMNS})
        """,
        [os.path.basename(csv_path), csv_path],
    )
    rows = con.execute("SELECT count(*) FROM raw.paysim_transactions").fetchone()[0]
    con.close()
    if rows == 0:
        raise SystemExit(f"{csv_path} has no data rows.")
    print(f"Loaded {rows:,} rows into raw.paysim_transactions")
    return rows
