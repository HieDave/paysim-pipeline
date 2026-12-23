with ranked as (
    select
        transaction_type,
        day_number,
        total_amount,
        row_number() over (
            partition by transaction_type
            order by total_amount desc
        ) as day_rank
    from mart_daily_summary
)

select *
from ranked
where day_rank <= 3
order by transaction_type, day_rank