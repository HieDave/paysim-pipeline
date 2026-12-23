-- One row per simulated day and transaction type, ready for a dashboard.

select
    h.day_number,
    h.assumed_date,
    f.transaction_type,
    count(*)                                        as transactions,
    sum(f.amount)                                   as total_amount,
    round(avg(f.amount), 2)                         as average_amount,
    count(*) filter (where f.is_fraud)              as fraud_transactions,
    coalesce(sum(f.amount) filter (where f.is_fraud), 0) as fraud_amount,
    count(*) filter (where f.is_fraud) / count(*)   as fraud_rate
from {{ ref('fct_transactions') }} as f
inner join {{ ref('dim_hour') }} as h using (step_number)
group by all
