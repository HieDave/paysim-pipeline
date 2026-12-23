"""
Runs the whole pipeline: load the CSV, build and test every dbt model, then
print a short summary from the finished tables.

Usage:
    python run_pipeline.py                          # uses data/paysim.csv
    python run_pipeline.py data/paysim_sample.csv   # any other PaySim file
"""
import os
import subprocess
import sys
import time

import duckdb

import load_raw

HERE = os.path.dirname(os.path.abspath(__file__))


def summary():
    con = duckdb.connect(load_raw.DB_PATH, read_only=True)
    print("\nBy transaction type:")
    print(f"  {'type':<10} {'transactions':>13} {'value':>20} {'fraud':>7} {'fraud rate':>11}")
    for t, n, value, fraud in con.execute(
        """SELECT type_label, count(*), sum(amount), sum(is_fraud::INT)
           FROM main_marts.fct_transactions JOIN main_marts.dim_transaction_type USING (transaction_type)
           GROUP BY 1 ORDER BY 2 DESC""").fetchall():
        print(f"  {t:<10} {n:>13,} {value:>20,.2f} {fraud:>7,} {fraud / n:>11.3%}")
    con.close()


def main():
    csv_path = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, "data", "paysim.csv")
    os.chdir(HERE)
    start = time.time()

    print("1. Loading raw data")
    load_raw.load(csv_path)

    print("\n2. Building and testing models with dbt")
    result = subprocess.run([sys.executable, "-c", "from dbt.cli.main import cli; cli()",
                             "build", "--profiles-dir", "."])
    if result.returncode != 0:
        sys.exit("\ndbt reported a failure. Read the first ERROR or FAIL above.")

    print("\n3. Summary")
    summary()
    print(f"\nDone in {time.time() - start:.0f}s. Warehouse: {load_raw.DB_PATH}")


if __name__ == "__main__":
    main()
