select
    destination_account_id,
    count(*) as times_received,
    sum(amount) as total_received
from fct_transactions
where transaction_type <> 'CASH_IN'
group by destination_account_id
having times_received >= 50
order by times_received desc