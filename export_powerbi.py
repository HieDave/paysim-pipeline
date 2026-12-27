"""
Exports small, clean tables for Power BI into the powerbi_data folder.

Power BI doesn't need 6 million rows for this dashboard. The fact table here has
one row per hour and transaction type, which gives the same totals and keeps the
report fast.

Usage:  python export_powerbi.py
"""
import os

import duckdb

OUT = "powerbi_data"

TABLES = {
    "fact_hourly": """
        select
            step_number,
            transaction_type,
            count(*)                                             as transactions,
            sum(amount)                                          as amount,
            count(*) filter (where is_fraud)                     as fraud_transactions,
            coalesce(sum(amount) filter (where is_fraud), 0)     as fraud_amount
        from fct_transactions
        group by step_number, transaction_type
        order by step_number, transaction_type
    """,
    "dim_hour": """
        select step_number, day_number, hour_of_day, assumed_date
        from dim_hour
        order by step_number
    """,
    "dim_transaction_type": """
        select transaction_type, type_label, money_direction
        from dim_transaction_type
        order by transaction_type
    """,
}


def main():
    os.makedirs(OUT, exist_ok=True)
    con = duckdb.connect("warehouse/paysim.duckdb", read_only=True)
    con.sql("SET search_path = 'main_marts'")

    for name, sql in TABLES.items():
        path = f"{OUT}/{name}.csv"
        con.execute(f"copy ({sql}) to '{path}' (header, delimiter ',')")
        rows = con.execute(f"select count(*) from read_csv('{path}')").fetchone()[0]
        print(f"  {path:<42}{rows:>7,} rows")

    # The export must add up to exactly the same totals as the warehouse
    check = """select sum({n})::bigint, sum(amount)::decimal(38,2), sum({f})::bigint from {t}"""
    exported = con.execute(check.format(
        n="transactions", f="fraud_transactions",
        t=f"read_csv('{OUT}/fact_hourly.csv', types={{'amount': 'DECIMAL(18,2)'}})")).fetchone()
    warehouse = con.execute(check.format(n="1", f="is_fraud::int", t="fct_transactions")).fetchone()
    con.close()
    if exported != warehouse:
        raise SystemExit(f"Totals don't match. Export: {exported}  Warehouse: {warehouse}")

    print("\nTotals match the warehouse. Power BI should show:")
    print(f"  Transactions  {exported[0]:,}")
    print(f"  Value         {exported[1]:,.2f}")
    print(f"  Frauds        {exported[2]:,}")


if __name__ == "__main__":
    main()
