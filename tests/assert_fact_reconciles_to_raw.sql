-- Nothing lost, duplicated or changed between the raw load and the final table.
-- A dbt test passes when it returns no rows.

with raw_totals as (
    select count(*) as n, sum(amount) as total, sum(isFraud) as fraud
    from {{ source('raw', 'paysim_transactions') }}
),

fact_totals as (
    select count(*) as n, sum(amount) as total, count(*) filter (where is_fraud) as fraud
    from {{ ref('fct_transactions') }}
)

select r.n as raw_rows, f.n as fact_rows, r.total as raw_total, f.total as fact_total
from raw_totals as r
cross join fact_totals as f
where r.n is distinct from f.n
   or r.total is distinct from f.total
   or r.fraud is distinct from f.fraud
