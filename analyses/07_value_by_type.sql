with totals as (
    select
        transaction_type,
        sum(total_amount) as total_value
    from mart_daily_summary
    group by transaction_type
)

select
    transaction_type,
    total_value,
    total_value * 100.0 / sum(total_value) over () as pct_of_total,
    rank() over (order by total_value desc) as rank
from totals
order by total_value desc
