with daily as (
    select day_number, sum(total_amount) as total_value
    from mart_daily_summary
    group by day_number
)

select
    day_number,
    total_value,
    sum(total_value) over (order by day_number)  as running_total,
    round(100.0 * running_total / sum(total_value) over (), 1) as pct_of_month
from daily
order by day_number