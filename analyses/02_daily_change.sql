with daily as (
    select
        day_number,
        sum(total_amount) as total_value
    from mart_daily_summary
    group by day_number
)

select
    day_number,
    total_value,
    lag(total_value) over (order by day_number)              as previous_day,
    total_value - previous_day                      as change,
    round(100.0 * (total_value - previous_day) / previous_day, 1) as change_pct
from daily
order by day_number