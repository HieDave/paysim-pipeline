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
    case
        when day_number >= 7 then
            round(avg(total_value) over (
                order by day_number
                rows between 6 preceding and current row
            ), 2)
    end as moving_avg_7d
from daily
order by day_number