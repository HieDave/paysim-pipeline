# PaySim Mobile Money Pipeline

**SQL · dbt · DuckDB · Python · scikit-learn · Power BI**

From 6.4 million raw transactions to a tested warehouse, SQL analysis, a fraud model and a Power BI dashboard.

![Overview page of the Power BI dashboard](images/overview.png)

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

## What the data shows

Ten SQL queries in [`analyses/`](analyses) answer business questions on the finished tables. The main findings, from the full dataset:

- **Transfers and cash-outs move most of the money.** Transfers are 42.4% of all value and cash-outs 34.5%, while debits are about 0.02%.
- **Value more than doubled on day 13, driven mainly by transfers.** It rose from 58 to 139 billion in a day. The 10 biggest receivers took only about 1.5% of that day's transfers, so it was spread across many accounts.
- **Activity is front-loaded.** 94.3% of the month's value moved in the first 17 days.
- **Fraud doesn't increase at night, but its rate does.** Every hour of the day has between 274 and 375 frauds, while genuine transactions almost stop. Between 2 and 5 am, about 1 transaction in 6 is fraud.
- **Fraud is rare but expensive.** It is 0.13% of transactions but 1.05% of the money, so the average fraud is about 8 times the size of the average transaction.
- **The worst day for fraud by value was a busy one.** Day 17 had the highest fraud value for both cash-outs and transfers, yet fraud was only 1.2% and 1.1% of their value that day.

PaySim is simulated, so these describe the simulator and not real customer behaviour.

| Technique | Query |
|---|---|
| `LAG`, moving average, running total | `02`, `03`, `06` |
| Top N per group with `ROW_NUMBER` and `PARTITION BY` | `04`, `10` |
| Joins and conditional counts | `05`, `08` |
| Share of total and `RANK` | `07` |
| `HAVING` | `09` |

## Dashboard

Built in Power BI on small tables exported by `export_powerbi.py`, one row per hour and transaction type. The export checks that its totals match the warehouse. Open `paysim_dashboard.pbix` in Power BI Desktop to click through it.

![Fraud page: frauds and fraud rate by hour](images/fraud.png)

![Fraud model page: results by method](images/model.png)

## Can a model spot the fraud?

`fraud_model.py` trains the same kind of model twice, once with only realistic information and once with the balance columns that give PaySim's fraud away. It learns from days 1 to 12, the model type is chosen on days 13 and 14, and the results below are from days 15 to 31, which it had never seen (4,446 frauds among transfers and cash-outs).

| Method | Checked | Caught | Precision | Recall |
|---|---|---|---|---|
| Always say "not fraud" (99.35% accurate) | 0 | 0 | - | 0.0% |
| Pick 1% at random | 6,794 | 44 | 0.7% | 1.0% |
| **Realistic model, riskiest 1%** | 6,794 | 2,481 | 36.5% | 55.8% |
| Model with the balance columns, riskiest 1% | 6,794 | 4,437 | 65.3% | 99.8% |
| One rule: the payment empties the account | 4,327 | 4,327 | 100.0% | 97.3% |

- **Accuracy is useless here.** Calling everything genuine scores 99.35% and catches nothing.
- **The 99.8% is not a good model, it is a warning.** The balance columns contain a pattern the simulator created, so I don't treat that score as real.
- **The realistic model is the honest result.** Checking 1% of transfers and cash-outs catches 55.8% of their fraud, about 56 times better than checking at random.
- **Its limits:** part of its skill comes from the simulator's quiet nights, when fraud carries on but customers don't. It would need testing on real data before anyone relied on it.

## Tests

30 dbt tests run on every build. They check that ids are unique, that every fact row joins to its dimensions, that only known transaction types appear, that no amount is negative, and that **row counts, total value and fraud counts match the raw file exactly** at the end of the pipeline. If a test fails, dbt stops building the tables that depend on it.

## Run it

Needs Python 3.10 to 3.14.

```bash
pip install -r requirements.txt
# download PaySim from Kaggle and save it as data/paysim.csv
python run_pipeline.py
```

To explore the finished tables:

```bash
python look.py                                  # list the tables
python look.py dim_hour                         # columns and example rows
python query.py analyses/04_top_days_by_type.sql # run a query
python fraud_model.py                           # train and score the fraud models
python export_powerbi.py                        # tables for the dashboard
```

To browse the documentation and the lineage graph dbt generates:

```bash
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```

## Next

- Tableau Public version of the dashboard, viewable online