select
    day_number,
    sum(total_amount) as total_value
from mart_daily_summary
group by day_number
order by day_number