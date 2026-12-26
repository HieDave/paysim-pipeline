with ranked as (
    select
        transaction_type,
        day_number,
        fraud_amount,
        total_amount,
        row_number() over (
            partition by transaction_type
            order by fraud_amount desc
        ) as day_rank
    from mart_daily_summary
    where fraud_amount > 0
)

select
    transaction_type,
    day_number,
    fraud_amount,
    round(100.0 * fraud_amount / total_amount, 1) as fraud_pct
from ranked
where day_rank = 1
order by transaction_type