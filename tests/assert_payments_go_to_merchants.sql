-- Payments go to merchants, and nothing else does.

select transaction_id, transaction_type, destination_account_id
from {{ ref('stg_transactions') }}
where (transaction_type = 'PAYMENT') <> is_merchant_destination
