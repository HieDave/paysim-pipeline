# PaySim Mobile Money Pipeline

An end-to-end data pipeline for mobile money transactions: a raw CSV is loaded into a local **DuckDB** warehouse, then cleaned, modelled and tested with **dbt**. One command builds everything.

The data is [PaySim](https://www.kaggle.com/datasets/ealaxi/paysim1), a public **synthetic** dataset that imitates a month of an African mobile money service. It contains no real customers.

```mermaid
flowchart LR
  A[PaySim CSV] -->|load_raw.py| B[(raw)]
  B -->|dbt| C[staging<br/>clean names, types]
  C -->|dbt| D[marts<br/>facts, dimensions, daily summary]
  D --> E[SQL analysis, fraud model, dashboards]
```

## The tables

| Table | One row per | Purpose |
|---|---|---|
| `stg_transactions` | transaction | Clean names and types, no business logic |
| `fct_transactions` | transaction | The main table, with balance checks |
| `dim_account` | account | Customers and merchants, with activity totals |
| `dim_hour` | simulated hour | Day, hour of day and an assumed date |
| `dim_transaction_type` | type | Labels and which way money moves |
| `mart_daily_summary` | day and type | Ready for a dashboard |

This is a star schema: one central fact table joined to small descriptive tables.

## What the data needed

Measured on the full dataset (6,362,620 transactions, 8,213 of them fraud):

- **Merchant balances are never recorded.** PaySim stores 0, which looks like an empty account, so staging turns them into nulls.
- **Some balances are off by one cent** because of rounding in the simulator (about 5% of rows in a 10% sample). The balance check allows one cent, after which only 54 of the 6.4 million rows don't match.
- **There are no dates**, only hour numbers. `dim_hour` adds dates from an assumed start (1 January 2025, set in `dbt_project.yml`). They are for charts only.
- **Fraud looks far too tidy.** 8,018 of 8,213 frauds (97.6%) empty the sender's account exactly, and no genuine transaction does. A single rule would catch nearly all of it, so any fraud model trained on the balance columns will look better than it could in real life.

- **PaySim's built-in fraud flag is almost useless.** It marks only 16 transactions in the whole dataset.

These figures come from [`analyses/readme_figures.sql`](analyses/readme_figures.sql).

## Tests

30 dbt tests run on every build. They check that ids are unique, that every fact row joins to its dimensions, that only known transaction types appear, that no amount is negative, and that **row counts, total value and fraud counts match the raw file exactly** at the end of the pipeline. If a test fails, dbt stops building the tables that depend on it.

## Run it

Needs Python 3.10 to 3.14.

```bash
pip install -r requirements.txt
# download PaySim from Kaggle and save it as data/paysim.csv
python run_pipeline.py
```

To run any query against the finished tables:

```bash
python query.py analyses/readme_figures.sql
```

To browse the documentation and the lineage graph dbt generates:

```bash
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```

## Next

- SQL analysis with CTEs and window functions
- Fraud model with scikit-learn, evaluated with and without the giveaway balance columns
- Power BI and Tableau Public dashboards