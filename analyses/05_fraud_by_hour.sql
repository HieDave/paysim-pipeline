select
    h.hour_of_day,
    count(*)                              as transactions,
    count(*) filter (where f.is_fraud)    as frauds,
    round(100.0 * frauds / transactions, 3)     as fraud_rate_pct
from fct_transactions as f
inner join dim_hour as h
    on f.step_number = h.step_number
group by h.hour_of_day
order by h.hour_of_day