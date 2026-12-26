with receivers as (
    select
        f.destination_account_id,
        sum(f.amount) as total_received
    from fct_transactions as f
    inner join dim_hour as h
        on f.step_number = h.step_number
    where h.day_number = 13
        and f.transaction_type = 'TRANSFER'
    group by f.destination_account_id
)

select
    destination_account_id,
    total_received,
    sum(total_received) over ()  as all_transfers,
    round(100.0 * total_received / all_transfers, 2)  as pct_of_transfers
from receivers
order by total_received desc
limit 10